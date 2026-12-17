package org.therma;

import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.*;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Acquisition has its own approved REAL scope; diagnostic fixtures cannot enter it. */
@RestController
class IngestionController {
    record Request(UUID projectId, UUID aoiVersionId, String provider, JsonNode config, UUID thermalAssetId) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final ObjectMapper json;
    private final JobController jobs;
    IngestionController(JdbcTemplate db, ProjectAccess access, ObjectMapper json, JobController jobs) {
        this.db=db; this.access=access; this.json=json; this.jobs=jobs;
    }
    static void validateConfig(JsonNode config, JsonNode study) {
        if (config==null || !config.isObject()) throw new DomainError(422,"Acquisition config must be an object");
        Set<String> allowed=Set.of("startDate","endDate","maxCloudPercent","maxScenes","minValidFraction","maxStUncertaintyK","minCloudDistanceKm","maxPages","sentinelMatchDays","referenceDatetime");
        config.fieldNames().forEachRemaining(k -> { if (!allowed.contains(k)) throw new DomainError(422,"Unknown acquisition parameter"); });
        try {
            LocalDate start=LocalDate.parse(config.path("startDate").asText("2023-06-01"));
            LocalDate end=LocalDate.parse(config.path("endDate").asText("2026-09-30"));
            if (start.isAfter(end) || start.isBefore(LocalDate.parse(study.path("startDate").asText())) || end.isAfter(LocalDate.parse(study.path("endDate").asText()))) throw new IllegalArgumentException();
            if (config.has("referenceDatetime")) {
                var reference=java.time.OffsetDateTime.parse(config.get("referenceDatetime").asText());
                if (reference.toLocalDate().isBefore(LocalDate.parse(study.path("startDate").asText())) || reference.toLocalDate().isAfter(LocalDate.parse(study.path("endDate").asText()))) throw new IllegalArgumentException();
            }
            for (var entry:Map.of("maxCloudPercent",100.,"maxScenes",10.,"minValidFraction",1.,"maxStUncertaintyK",100.,"minCloudDistanceKm",100.,"maxPages",50.,"sentinelMatchDays",60.).entrySet()) {
                JsonNode n=config.get(entry.getKey());
                if (n!=null && (!n.isNumber() || !Double.isFinite(n.asDouble()) || n.asDouble()<0 || n.asDouble()>entry.getValue())) throw new IllegalArgumentException();
            }
            for (String k:List.of("maxScenes","maxPages","sentinelMatchDays")) if (config.has(k) && (!config.get(k).isIntegralNumber() || config.get(k).asInt()< (k.equals("sentinelMatchDays")?0:1))) throw new IllegalArgumentException();
        } catch (RuntimeException error) { throw new DomainError(422,"Invalid parameters or dates outside approved study"); }
    }
    @PostMapping("/api/v1/ingestion/runs") @ResponseStatus(HttpStatus.ACCEPTED) @Transactional
    JobController.Job submit(@RequestBody Request request, @RequestHeader(value="Idempotency-Key",defaultValue="") String key, Authentication auth) {
        if (request.projectId()==null) throw new DomainError(422,"Project is required");
        access.membership(request.projectId(),auth,true);
        if (request.aoiVersionId()==null || !List.of("LANDSAT","SENTINEL2","OSM","LANDSAT_LST","POPULATION").contains(request.provider()==null?"":request.provider()) || !key.matches("[A-Za-z0-9_-]{1,128}")) throw new DomainError(422,"Supply an approved AOI, supported provider and Idempotency-Key");
        access.lock(request.projectId());
        var approvals=db.queryForList("""
            SELECT s.id,s.geometry_sha256,s.source::text,s.study::text,ST_AsGeoJSON(v.geom,15) geometry
            FROM therma.study_approval s JOIN control.aoi_version v ON v.id=s.aoi_version_id
            JOIN control.aoi a ON a.id=v.aoi_id JOIN control.project p ON p.id=a.project_id
            JOIN therma.aoi_proposal proposal ON proposal.proposal_key=s.proposal_key AND proposal.version=s.proposal_version
            WHERE v.id=? AND p.id=? AND p.data_mode='REAL' AND NOT a.archived
              AND ST_OrderingEquals(v.geom,proposal.geom) AND s.geometry_sha256=proposal.geometry_sha256 AND s.source=proposal.source
            """,request.aoiVersionId(),request.projectId());
        if (approvals.size()!=1) throw new DomainError(422,"An exact approved active REAL AOI version is required");
        var a=approvals.getFirst();
        JsonNode study=jobs.parse((String)a.get("study"));
        boolean lst=request.provider().equals("LANDSAT_LST");
        boolean population=request.provider().equals("POPULATION");
        if (population) {if(request.config()==null || !request.config().isObject() || request.config().size()!=0) throw new DomainError(422,"Population uses only the retained approved product and empty config");}
        else if (lst) validateLst(request.config()); else validateConfig(request.config(),study);
        List<Map<String,Object>> inputs=new ArrayList<>();
        String sourceItemId=null;
        if (lst) {
            var thermal=db.queryForList("SELECT collection_id,item_id FROM therma.acquired_asset WHERE id=? AND project_id=? AND provider='LANDSAT' AND asset_name='lwir11'",request.thermalAssetId(),request.projectId());
            if (thermal.size()!=1) throw new DomainError(422,"Select a thermal original in this project");
            var t=thermal.getFirst(); sourceItemId=(String)t.get("item_id");
            inputs=db.queryForList("SELECT id,asset_name,sha256,byte_size,metadata::text FROM therma.acquired_asset WHERE project_id=? AND provider='LANDSAT' AND collection_id=? AND item_id=? AND asset_name IN ('lwir11','qa_pixel','qa_radsat','qa','cdist','mtl.json','mtl.xml') ORDER BY asset_name",request.projectId(),t.get("collection_id"),t.get("item_id"));
            if (inputs.size()!=6 || inputs.stream().map(i->i.get("asset_name")).distinct().count()!=6) throw new DomainError(422,"A single unambiguous thermal/QA/MTL product version is required");
            for (var input:inputs) input.put("metadata",jobs.parse((String)input.get("metadata")));
        }
        ObjectNode config=(ObjectNode)request.config();
        var sorted=json.createObjectNode(); new TreeSet<String>(allowedFields(config)).forEach(k->sorted.set(k,config.get(k)));
        String hash=JobController.sha256(jobs.encode(lst?List.of(request.projectId(),request.aoiVersionId(),request.provider(),sorted,request.thermalAssetId()):List.of(request.projectId(),request.aoiVersionId(),request.provider(),sorted)).getBytes(StandardCharsets.UTF_8));
        var existing=db.queryForList("SELECT id,request_hash FROM control.job WHERE project_id=? AND idempotency_key=?",request.projectId(),key);
        if (!existing.isEmpty()) {
            if (!hash.equals(existing.getFirst().get("request_hash"))) throw new DomainError(409,"Idempotency key already has a different request");
            return jobs.readJob((UUID)existing.getFirst().get("id"));
        }
        if (db.queryForObject("SELECT count(*) FROM control.job WHERE project_id=? AND state IN ('QUEUED','RUNNING','VALIDATING')",Integer.class,request.projectId())>=20) throw new DomainError(429,"Project has 20 active jobs");
        ObjectNode snapshot=json.createObjectNode();
        snapshot.put("schemaVersion",1).put("dataMode","REAL").put("reviewStatus","PENDING").put("provider",request.provider())
            .put("approvalId",a.get("id").toString()).put("geometrySha256",(String)a.get("geometry_sha256")).put("aoiVersionId",request.aoiVersionId().toString());
        snapshot.set("algorithm",json.valueToTree(Map.of("id",population?"POPULATION":lst?"LANDSAT_LST":"ACQUIRE","version",population?"1.1.0":"1.0.0")));
        snapshot.set("geometry",jobs.parse((String)a.get("geometry"))); snapshot.set("study",study);
        if (population) snapshot.set("product",PopulationController.product());
        snapshot.set("source",jobs.parse((String)a.get("source"))); snapshot.set("config",sorted);
        if (lst) { snapshot.set("inputs",json.valueToTree(inputs)); snapshot.put("sourceItemId",sourceItemId); }
        UUID run=UUID.randomUUID(), job=UUID.randomUUID();
        db.update("INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) VALUES (?,?,?,?,?,?::jsonb)",run,request.projectId(),request.aoiVersionId(),population?"POPULATION":lst?"LANDSAT_LST":"ACQUIRE",population?"1.1.0":"1.0.0",jobs.encode(snapshot));
        db.update("INSERT INTO control.job(id,project_id,run_id,idempotency_key,request_hash,state) VALUES (?,?,?,?,?,'QUEUED')",job,request.projectId(),run,key,hash);
        jobs.event(job); access.audit(request.projectId(),auth,"ACQUISITION_SUBMITTED",job);
        return jobs.readJob(job);
    }
    static void validateLst(JsonNode config) {
        if (config==null || !config.isObject()) throw new DomainError(422,"LST config must be an object");
        config.fieldNames().forEachRemaining(k->{if (!Set.of("minValidFraction","maxStUncertaintyK","minCloudDistanceKm","excludeBoundaryCells").contains(k)) throw new DomainError(422,"Unsupported LST parameter; approved grid/CRS cannot change");});
        for (String k:List.of("minValidFraction","maxStUncertaintyK","minCloudDistanceKm")) if (config.has(k) && (!config.get(k).isNumber() || !Double.isFinite(config.get(k).asDouble()) || config.get(k).asDouble()<0 || config.get(k).asDouble()>(k.equals("minValidFraction")?1:100))) throw new DomainError(422,"Invalid LST QA parameter");
        if (config.has("excludeBoundaryCells") && !config.get("excludeBoundaryCells").isBoolean()) throw new DomainError(422,"Boundary policy must be boolean");
    }
    @PostMapping("/api/v1/analysis/lst/runs") @ResponseStatus(HttpStatus.ACCEPTED) @Transactional
    JobController.Job lst(@RequestBody Request request,@RequestHeader(value="Idempotency-Key",defaultValue="") String key,Authentication auth) {
        if (!"LANDSAT_LST".equals(request.provider()) || request.thermalAssetId()==null) throw new DomainError(422,"LST requires an original thermal asset");
        return submit(request,key,auth);
    }
    private static List<String> allowedFields(JsonNode node) { List<String> keys=new ArrayList<>(); node.fieldNames().forEachRemaining(keys::add); return keys; }

    @GetMapping("/api/v1/ingestion/assets")
    Map<String,Object> assets(@RequestParam UUID projectId, @RequestParam(required=false) UUID cursor, @RequestParam(defaultValue="50") int limit, Authentication auth) {
        access.membership(projectId,auth,false);
        if (limit<1 || limit>100) throw new DomainError(400,"Limit must be between 1 and 100");
        var rows=db.queryForList("SELECT id,run_id,provider,collection_id,item_id,asset_name,sha256,byte_size,metadata::text FROM therma.acquired_asset WHERE project_id=? AND (?::uuid IS NULL OR id>?::uuid) ORDER BY id LIMIT ?",projectId,cursor,cursor,limit+1);
        boolean more=rows.size()>limit;
        if (more) rows=rows.subList(0,limit);
        for (var row:rows) row.put("metadata",jobs.parse((String)row.get("metadata")));
        Map<String,Object> page=new HashMap<>(); page.put("items",rows); page.put("nextCursor",more?rows.getLast().get("id"):null); return page;
    }
}

package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Exploratory urban-relative A02 results; matched-reference inference fails closed. */
@RestController
class HotspotController {
    record Request(UUID projectId,UUID aoiVersionId,List<UUID> sourceRunIds,String referenceKind) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final JobController jobs;
    HotspotController(JdbcTemplate db,ProjectAccess access,JobController jobs) {this.db=db;this.access=access;this.jobs=jobs;}

    @PostMapping("/api/v1/analysis/hotspots/runs") @ResponseStatus(HttpStatus.ACCEPTED) @Transactional
    JobController.Job submit(@RequestBody Request request,@RequestHeader(value="Idempotency-Key",defaultValue="") String key,Authentication auth) {
        if (request.projectId()==null) throw new DomainError(422,"Project is required");
        access.membership(request.projectId(),auth,true);access.lock(request.projectId());
        if (request.aoiVersionId()==null || request.sourceRunIds()==null || request.sourceRunIds().isEmpty() || request.sourceRunIds().size()>20 || request.sourceRunIds().contains(null) || new HashSet<>(request.sourceRunIds()).size()!=request.sourceRunIds().size() || !key.matches("[A-Za-z0-9_-]{1,128}")) throw new DomainError(422,"Approved AOI, 1 to 20 distinct published LST runs and Idempotency-Key required");
        if (!"URBAN_RELATIVE".equals(request.referenceKind())) throw new DomainError(422,"Only explicit exploratory URBAN_RELATIVE is available; matched reference is not scientifically approved");
        var ids=request.sourceRunIds().stream().sorted().toList();
        String hash=JobController.sha256(jobs.encode(List.of(request.projectId(),request.aoiVersionId(),ids,request.referenceKind())).getBytes(StandardCharsets.UTF_8));
        var existing=db.queryForList("SELECT id,request_hash FROM control.job WHERE project_id=? AND idempotency_key=?",request.projectId(),key);
        if (!existing.isEmpty()) {
            if (!hash.equals(existing.getFirst().get("request_hash"))) throw new DomainError(409,"Idempotency key already has a different request");
            return jobs.readJob((UUID)existing.getFirst().get("id"));
        }
        var approvals=db.queryForList("""
            SELECT s.id,s.geometry_sha256,s.study::text,s.source::text,ST_AsGeoJSON(v.geom,15) geometry
            FROM therma.study_approval s JOIN control.aoi_version v ON v.id=s.aoi_version_id
            JOIN control.aoi a ON a.id=v.aoi_id JOIN control.project p ON p.id=a.project_id
            JOIN therma.aoi_proposal proposal ON proposal.proposal_key=s.proposal_key AND proposal.version=s.proposal_version
            WHERE v.id=? AND p.id=? AND p.data_mode='REAL' AND NOT a.archived
              AND ST_OrderingEquals(v.geom,proposal.geom) AND s.geometry_sha256=proposal.geometry_sha256 AND s.source=proposal.source
            """,request.aoiVersionId(),request.projectId());
        if (approvals.size()!=1) throw new DomainError(422,"Exact approved active REAL AOI required");
        var approval=approvals.getFirst();
        List<Map<String,Object>> sources=new ArrayList<>();
        for (UUID id:ids) {
            var rows=db.queryForList("SELECT a.manifest::text,a.sha256 FROM control.run_artifact a JOIN control.analysis_run r ON r.id=a.run_id JOIN control.job j ON j.run_id=r.id WHERE r.id=? AND r.project_id=? AND r.aoi_version_id=? AND r.algorithm_id='LANDSAT_LST' AND j.state='SUCCEEDED'",id,request.projectId(),request.aoiVersionId());
            if (rows.size()!=1) throw new DomainError(422,"Every source must be a published LST run for this project and exact AOI");
            JsonNode m=jobs.parse((String)rows.getFirst().get("manifest")),grid=null,thermal=null;
            for (JsonNode asset:m.path("result").path("assets")) if (asset.path("asset").asText().equals("grid-cells.json")) {if (grid!=null) throw new DomainError(422,"Ambiguous source grid");grid=asset;}
            for (JsonNode input:m.path("inputs")) if (input.path("asset_name").asText().equals("lwir11")) thermal=input;
            if (grid==null || thermal==null || !m.path("geometrySha256").asText().equals(approval.get("geometry_sha256"))) throw new DomainError(422,"Complete exact source grid and thermal lineage required");
            sources.add(Map.of("runId",id,"manifestSha256",rows.getFirst().get("sha256"),"sceneId",m.path("sourceItemId").asText(),"sensor",thermal.path("metadata").path("platform").asText(),"acquiredAt",thermal.path("metadata").path("acquiredAt").asText(),"sourceSha256",thermal.path("sha256").asText(),"sourceHashes",grid.path("metadata").path("sourceHashes"),"gridAsset",grid));
        }
        if (db.queryForObject("SELECT count(*) FROM control.job WHERE project_id=? AND state IN ('QUEUED','RUNNING','VALIDATING')",Integer.class,request.projectId())>=20) throw new DomainError(429,"Project has 20 active jobs");
        ObjectNode snapshot=(ObjectNode)jobs.parse("{}");
        snapshot.put("schemaVersion",1).put("dataMode","REAL").put("provider","HOTSPOT").put("reviewStatus","PENDING").put("referenceKind","URBAN_RELATIVE")
            .put("aoiVersionId",request.aoiVersionId().toString()).put("geometrySha256",(String)approval.get("geometry_sha256")).put("approvalId",approval.get("id").toString());
        snapshot.set("geometry",jobs.parse((String)approval.get("geometry")));
        snapshot.set("study",jobs.parse((String)approval.get("study")));snapshot.set("source",jobs.parse((String)approval.get("source")));
        snapshot.set("algorithm",jobs.parse("{\"id\":\"HOTSPOT_PERSISTENCE\",\"version\":\"1.0.0\"}"));
        snapshot.set("sources",new com.fasterxml.jackson.databind.ObjectMapper().valueToTree(sources));
        if (jobs.encode(snapshot).getBytes(StandardCharsets.UTF_8).length>524288) throw new DomainError(422,"Input snapshot exceeds bounded job limit");
        UUID run=UUID.randomUUID(),job=UUID.randomUUID();
        db.update("INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) VALUES (?,?,?,'HOTSPOT_PERSISTENCE','1.0.0',?::jsonb)",run,request.projectId(),request.aoiVersionId(),jobs.encode(snapshot));
        db.update("INSERT INTO control.job(id,project_id,run_id,idempotency_key,request_hash,state) VALUES (?,?,?,?,?,'QUEUED')",job,request.projectId(),run,key,hash);
        jobs.event(job);access.audit(request.projectId(),auth,"HOTSPOTS_SUBMITTED",job);return jobs.readJob(job);
    }
    static void publishCells(JdbcTemplate db,JobController.Job job,JsonNode result) {
        if (!result.path("summary").path("publicationStatus").asText().equals("EXPLORATORY")) throw new DomainError(422,"Explicit exploratory status required");
        for (JsonNode c:result.path("cells")) {
            String[] xy=c.get(1).asText().substring(1).split("N");int x=Integer.parseInt(xy[0]),y=Integer.parseInt(xy[1]);
            db.update("INSERT INTO therma.hotspot_cell(project_id,run_id,ordinal,cell_id,valid_observations,valid_dates,median_anomaly_k,anomaly_iqr_k,persistence,null_reason,interval95,area_m2,geom) VALUES (?,?,?,?,?,?,?,?,?,?,?::jsonb,?,ST_MakeEnvelope(?,?,?,?,32640))",job.projectId(),job.runId(),c.get(0).asInt(),c.get(1).asText(),c.get(2).asInt(),c.get(3).asInt(),number(c.get(4)),number(c.get(5)),number(c.get(6)),c.get(7).isNull()?null:c.get(7).asText(),c.get(8).isNull()?null:c.get(8).toString(),c.get(9).asDouble(),x,y,x+100,y+100);
        }
        for (JsonNode c:result.path("components")) db.update("INSERT INTO therma.hotspot_component(project_id,run_id,component_id,cell_ids,area_m2,geom) VALUES (?,?,?,?::jsonb,?,ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(?),32640)))",job.projectId(),job.runId(),c.path("componentId").asText(),c.path("cellIds").toString(),c.path("areaM2").asDouble(),c.path("geometry").toString());
    }
    private static Double number(JsonNode n) {return n.isNull()?null:n.asDouble();}
    private void scope(UUID project,UUID run,Authentication auth) {
        access.membership(project,auth,false);
        if (db.queryForObject("SELECT count(*) FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id WHERE r.id=? AND r.project_id=? AND r.algorithm_id='HOTSPOT_PERSISTENCE' AND j.state='SUCCEEDED'",Integer.class,run,project)!=1) throw new DomainError(404,"Published exploratory hotspot run not found");
    }
    @GetMapping("/api/v1/hotspots/layers")
    Map<String,Object> layers(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,Authentication auth) {
        access.membership(projectId,auth,false);
        var rows=db.queryForList("SELECT r.id,a.manifest::text FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id JOIN control.run_artifact a ON a.run_id=r.id WHERE r.project_id=? AND r.aoi_version_id=? AND r.algorithm_id='HOTSPOT_PERSISTENCE' AND j.state='SUCCEEDED' ORDER BY j.updated_at DESC LIMIT 50",projectId,aoiVersionId);
        return Map.of("items",rows.stream().map(r->Map.of("runId",r.get("id"),"aoiVersionId",aoiVersionId,"summary",jobs.parse((String)r.get("manifest")).path("result").path("summary"))).toList());
    }
    @GetMapping("/api/v1/hotspots/cells")
    Map<String,Object> cells(@RequestParam UUID projectId,@RequestParam UUID runId,@RequestParam(defaultValue="0") int cursor,@RequestParam(defaultValue="50") int limit,Authentication auth) {
        scope(projectId,runId,auth);
        if (cursor<0 || limit<1 || limit>100) throw new DomainError(400,"Invalid cell page");
        var rows=db.queryForList("SELECT ordinal,cell_id,valid_observations,valid_dates,median_anomaly_k,anomaly_iqr_k,persistence,null_reason,interval95::text,area_m2 FROM therma.hotspot_cell WHERE project_id=? AND run_id=? AND ordinal>? ORDER BY ordinal LIMIT ?",projectId,runId,cursor,limit+1);
        boolean more=rows.size()>limit;if (more) rows=rows.subList(0,limit);
        for (var row:rows) if (row.get("interval95")!=null) row.put("interval95",jobs.parse((String)row.get("interval95")));
        Map<String,Object> page=new HashMap<>();page.put("items",rows);page.put("nextCursor",more?rows.getLast().get("ordinal"):null);return page;
    }
    @GetMapping("/api/v1/hotspots")
    Map<String,Object> components(@RequestParam UUID projectId,@RequestParam UUID runId,@RequestParam(defaultValue="") String cursor,@RequestParam(defaultValue="50") int limit,Authentication auth) {
        scope(projectId,runId,auth);
        if (!cursor.matches("[0-9a-f]{0,64}") || limit<1 || limit>100) throw new DomainError(400,"Invalid component page");
        var rows=db.queryForList("SELECT component_id,cell_ids::text,area_m2,ST_AsGeoJSON(ST_Transform(geom,4326),9) geometry FROM therma.hotspot_component WHERE project_id=? AND run_id=? AND component_id>? ORDER BY component_id LIMIT ?",projectId,runId,cursor,limit+1);
        boolean more=rows.size()>limit;if (more) rows=rows.subList(0,limit);
        for (var row:rows) {row.put("cell_ids",jobs.parse((String)row.get("cell_ids")));row.put("geometry",jobs.parse((String)row.get("geometry")));}
        Map<String,Object> page=new HashMap<>();page.put("items",rows);page.put("nextCursor",more?rows.getLast().get("component_id"):null);return page;
    }
}

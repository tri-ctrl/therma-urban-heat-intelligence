package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.charset.StandardCharsets;
import java.time.OffsetDateTime;
import java.util.*;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Optical observations and explicitly historical classification context; no canopy inference. */
@RestController
class VegetationController {
    record Request(UUID projectId,UUID aoiVersionId,UUID opticalAssetId) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final JobController jobs;
    VegetationController(JdbcTemplate db,ProjectAccess access,JobController jobs) {this.db=db;this.access=access;this.jobs=jobs;}

    @PostMapping("/api/v1/analysis/vegetation/runs") @ResponseStatus(HttpStatus.ACCEPTED) @Transactional
    JobController.Job submit(@RequestBody Request request,@RequestHeader(value="Idempotency-Key",defaultValue="") String key,Authentication auth) {
        if (request.projectId()==null) throw new DomainError(422,"Project is required");
        access.membership(request.projectId(),auth,true);access.lock(request.projectId());
        if (request.aoiVersionId()==null || request.opticalAssetId()==null || !key.matches("[A-Za-z0-9_-]{1,128}")) throw new DomainError(422,"Approved AOI, original optical asset and Idempotency-Key required");
        var approvals=db.queryForList("""
            SELECT s.id,s.geometry_sha256,s.source::text,s.study::text,ST_AsGeoJSON(v.geom,15) geometry
            FROM therma.study_approval s JOIN control.aoi_version v ON v.id=s.aoi_version_id
            JOIN control.aoi a ON a.id=v.aoi_id JOIN control.project p ON p.id=a.project_id
            JOIN therma.aoi_proposal proposal ON proposal.proposal_key=s.proposal_key AND proposal.version=s.proposal_version
            WHERE v.id=? AND p.id=? AND p.data_mode='REAL' AND NOT a.archived
              AND ST_OrderingEquals(v.geom,proposal.geom) AND s.geometry_sha256=proposal.geometry_sha256 AND s.source=proposal.source
            """,request.aoiVersionId(),request.projectId());
        if (approvals.size()!=1) throw new DomainError(422,"Exact approved active REAL AOI required");
        var a=approvals.getFirst();JsonNode study=jobs.parse((String)a.get("study"));
        var sources=db.queryForList("SELECT collection_id,item_id FROM therma.acquired_asset WHERE id=? AND project_id=? AND provider='SENTINEL2' AND asset_name='red'",request.opticalAssetId(),request.projectId());
        if (sources.size()!=1) throw new DomainError(422,"Select a Sentinel red original in this project");
        var s=sources.getFirst();
        var inputs=db.queryForList("SELECT id,asset_name,sha256,byte_size,metadata::text FROM therma.acquired_asset WHERE project_id=? AND provider='SENTINEL2' AND collection_id=? AND item_id=? AND asset_name IN ('red','nir','scl') ORDER BY asset_name",request.projectId(),s.get("collection_id"),s.get("item_id"));
        if (inputs.size()!=3 || inputs.stream().map(i->i.get("asset_name")).distinct().count()!=3) throw new DomainError(422,"Unambiguous original red/NIR/SCL set required");
        Set<String> dates=new HashSet<>();
        for (var input:inputs) {
            JsonNode metadata=jobs.parse((String)input.get("metadata"));input.put("metadata",metadata);
            try {
                var date=OffsetDateTime.parse(metadata.path("acquiredAt").asText()).toLocalDate();
                if (date.toString().compareTo(study.path("startDate").asText())<0 || date.toString().compareTo(study.path("endDate").asText())>0 || !study.path("seasonMonths").toString().contains(Integer.toString(date.getMonthValue()))) throw new IllegalArgumentException();
                dates.add(metadata.path("acquiredAt").asText());
            } catch (RuntimeException error) {throw new DomainError(422,"Original optical observation must be within the approved study season");}
        }
        if (dates.size()!=1) throw new DomainError(422,"Optical bands and QA must share one observation time");
        String hash=JobController.sha256(jobs.encode(request).getBytes(StandardCharsets.UTF_8));
        var existing=db.queryForList("SELECT id,request_hash FROM control.job WHERE project_id=? AND idempotency_key=?",request.projectId(),key);
        if (!existing.isEmpty()) {
            if (!hash.equals(existing.getFirst().get("request_hash"))) throw new DomainError(409,"Idempotency key already has a different request");
            return jobs.readJob((UUID)existing.getFirst().get("id"));
        }
        if (db.queryForObject("SELECT count(*) FROM control.job WHERE project_id=? AND state IN ('QUEUED','RUNNING','VALIDATING')",Integer.class,request.projectId())>=20) throw new DomainError(429,"Project has 20 active jobs");
        var context=db.queryForList("SELECT id,asset_name,sha256,byte_size,metadata::text FROM therma.acquired_asset WHERE project_id=? AND provider='VEGETATION' AND collection_id='esa-worldcover-v200-2021' AND item_id='N24E054' AND asset_name='worldcover-map.tif'",request.projectId());
        for (var input:context) input.put("metadata",jobs.parse((String)input.get("metadata")));
        ObjectNode snapshot=(ObjectNode)jobs.parse("{}");
        snapshot.put("schemaVersion",1).put("dataMode","REAL").put("provider","VEGETATION").put("reviewStatus","PENDING")
            .put("approvalId",a.get("id").toString()).put("aoiVersionId",request.aoiVersionId().toString()).put("geometrySha256",(String)a.get("geometry_sha256")).put("sourceItemId",(String)s.get("item_id"));
        snapshot.set("algorithm",jobs.parse("{\"id\":\"VEGETATION\",\"version\":\"1.0.0\"}"));
        snapshot.set("source",jobs.parse((String)a.get("source")));
        snapshot.set("geometry",jobs.parse((String)a.get("geometry")));snapshot.set("study",study);snapshot.set("config",jobs.parse("{}"));
        var json=new com.fasterxml.jackson.databind.ObjectMapper();snapshot.set("inputs",json.valueToTree(inputs));snapshot.set("contextInputs",json.valueToTree(context));
        UUID run=UUID.randomUUID(),job=UUID.randomUUID();
        db.update("INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) VALUES (?,?,?,'VEGETATION','1.0.0',?::jsonb)",run,request.projectId(),request.aoiVersionId(),jobs.encode(snapshot));
        db.update("INSERT INTO control.job(id,project_id,run_id,idempotency_key,request_hash,state) VALUES (?,?,?,?,?,'QUEUED')",job,request.projectId(),run,key,hash);
        jobs.event(job);access.audit(request.projectId(),auth,"VEGETATION_SUBMITTED",job);return jobs.readJob(job);
    }
    static void publishCells(JdbcTemplate db,JobController.Job job,JsonNode result) {
        TileController.publishCells(db,job,result);
        for (JsonNode c:result.path("landCoverCells")) db.update("INSERT INTO therma.vegetation_context_cell(project_id,run_id,cell_id,valid_fraction,null_reason,class_fractions) VALUES (?,?,?,?,?,?::jsonb)",job.projectId(),job.runId(),c.get(0).asText(),c.get(1).asDouble(),c.get(2).isNull()?null:c.get(2).asText(),c.get(3).isNull()?null:c.get(3).toString());
    }
    @GetMapping("/api/v1/vegetation/layers")
    Map<String,Object> layers(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,Authentication auth) {
        access.membership(projectId,auth,false);
        var rows=db.queryForList("SELECT r.id,a.manifest::text FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id JOIN control.run_artifact a ON a.run_id=r.id WHERE r.project_id=? AND r.aoi_version_id=? AND r.algorithm_id='VEGETATION' AND j.state='SUCCEEDED' ORDER BY j.updated_at DESC LIMIT 50",projectId,aoiVersionId);
        return Map.of("items",rows.stream().map(row->Map.of("runId",row.get("id"),"aoiVersionId",aoiVersionId,"summary",jobs.parse((String)row.get("manifest")).path("result").path("summary"))).toList());
    }
    @GetMapping("/api/v1/vegetation/cells")
    Map<String,Object> cells(@RequestParam UUID projectId,@RequestParam UUID runId,@RequestParam(defaultValue="0") int cursor,@RequestParam(defaultValue="50") int limit,Authentication auth) {
        access.membership(projectId,auth,false);
        if (db.queryForObject("SELECT count(*) FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id WHERE r.id=? AND r.project_id=? AND r.algorithm_id='VEGETATION' AND j.state='SUCCEEDED'",Integer.class,runId,projectId)!=1) throw new DomainError(404,"Published vegetation run not found");
        if (cursor<0 || limit<1 || limit>100) throw new DomainError(400,"Invalid cell page");
        var rows=db.queryForList("SELECT t.ordinal,t.cell_id,t.value,t.null_reason,t.valid_fraction,c.valid_fraction land_cover_valid_fraction,c.null_reason land_cover_null_reason,c.class_fractions::text FROM therma.tile_cell t JOIN therma.vegetation_context_cell c USING (project_id,run_id,cell_id) WHERE t.project_id=? AND t.run_id=? AND t.ordinal>? ORDER BY t.ordinal LIMIT ?",projectId,runId,cursor,limit+1);
        boolean more=rows.size()>limit;if (more) rows=rows.subList(0,limit);
        for (var row:rows) if (row.get("class_fractions")!=null) row.put("class_fractions",jobs.parse((String)row.get("class_fractions")));
        Map<String,Object> page=new HashMap<>();page.put("items",rows);page.put("nextCursor",more?rows.getLast().get("ordinal"):null);return page;
    }
}

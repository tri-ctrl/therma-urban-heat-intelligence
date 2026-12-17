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

/** Tagged current-map context only; never absence, historical use or heat exposure. */
@RestController
class UrbanObjectController {
    record Request(UUID projectId,UUID aoiVersionId,UUID contextAssetId) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final JobController jobs;
    UrbanObjectController(JdbcTemplate db,ProjectAccess access,JobController jobs) {this.db=db;this.access=access;this.jobs=jobs;}

    @PostMapping("/api/v1/analysis/urban-objects/runs") @ResponseStatus(HttpStatus.ACCEPTED) @Transactional
    JobController.Job submit(@RequestBody Request request,@RequestHeader(value="Idempotency-Key",defaultValue="") String key,Authentication auth) {
        if (request.projectId()==null) throw new DomainError(422,"Project is required");
        access.membership(request.projectId(),auth,true);access.lock(request.projectId());
        if (request.aoiVersionId()==null || request.contextAssetId()==null || !key.matches("[A-Za-z0-9_-]{1,128}")) throw new DomainError(422,"Approved AOI, retained OSM context asset and Idempotency-Key required");
        String hash=JobController.sha256(jobs.encode(request).getBytes(StandardCharsets.UTF_8));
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
        var sources=db.queryForList("""
            SELECT a.id,a.run_id,a.sha256,a.byte_size,a.metadata::text,m.sha256 manifest_sha256
            FROM therma.acquired_asset a JOIN control.analysis_run r ON r.id=a.run_id
            JOIN control.job j ON j.run_id=r.id JOIN control.run_artifact m ON m.run_id=r.id
            WHERE a.id=? AND a.project_id=? AND r.aoi_version_id=? AND a.provider='OSM'
              AND a.asset_name='context.geojson' AND j.state='SUCCEEDED'
            """,request.contextAssetId(),request.projectId(),request.aoiVersionId());
        if (sources.size()!=1) throw new DomainError(422,"Published retained OSM context for the exact project and AOI required");
        var source=sources.getFirst();
        source.put("metadata",jobs.parse((String)source.get("metadata")));
        if (db.queryForObject("SELECT count(*) FROM control.job WHERE project_id=? AND state IN ('QUEUED','RUNNING','VALIDATING')",Integer.class,request.projectId())>=20) throw new DomainError(429,"Project has 20 active jobs");
        ObjectNode snapshot=(ObjectNode)jobs.parse("{}");
        snapshot.put("schemaVersion",1).put("dataMode","REAL").put("provider","URBAN_OBJECTS").put("reviewStatus","PENDING")
            .put("aoiVersionId",request.aoiVersionId().toString()).put("geometrySha256",(String)approval.get("geometry_sha256")).put("approvalId",approval.get("id").toString());
        snapshot.set("geometry",jobs.parse((String)approval.get("geometry")));
        snapshot.set("study",jobs.parse((String)approval.get("study")));snapshot.set("source",jobs.parse((String)approval.get("source")));
        snapshot.set("algorithm",jobs.parse("{\"id\":\"URBAN_OBJECTS\",\"version\":\"1.0.0\"}"));
        snapshot.put("sourceRunId",source.get("run_id").toString()).put("sourceManifestSha256",(String)source.get("manifest_sha256"));
        snapshot.set("contextInput",new com.fasterxml.jackson.databind.ObjectMapper().valueToTree(source));
        UUID run=UUID.randomUUID(),job=UUID.randomUUID();
        db.update("INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) VALUES (?,?,?,'URBAN_OBJECTS','1.0.0',?::jsonb)",run,request.projectId(),request.aoiVersionId(),jobs.encode(snapshot));
        db.update("INSERT INTO control.job(id,project_id,run_id,idempotency_key,request_hash,state) VALUES (?,?,?,?,?,'QUEUED')",job,request.projectId(),run,key,hash);
        jobs.event(job);access.audit(request.projectId(),auth,"URBAN_OBJECTS_SUBMITTED",job);return jobs.readJob(job);
    }

    static void publishObjects(JdbcTemplate db,JobController.Job job,JsonNode verified,JsonNode summary) {
        if (!verified.isArray() || verified.size()>20000 || verified.size()!=summary.path("objectCount").asInt(-1)) throw new DomainError(422,"Bounded verified catalogue required");
        db.update("""
            INSERT INTO therma.urban_object(project_id,run_id,id,source_id,source_version,source_updated_at,timestamp_null_reason,categories,tags,source_asset_id,source_run_id,source_sha256,geom)
            SELECT ?,?,(o->>'id')::uuid,o->>'sourceId',(o->>'sourceVersion')::integer,(o->>'sourceUpdatedAt')::timestamptz,o->>'timestampNullReason',o->'categories',o->'tags',
                   (o->>'sourceAssetId')::uuid,(o->>'sourceRunId')::uuid,o->>'sourceSha256',ST_SetSRID(ST_GeomFromGeoJSON((o->'geometry')::text),4326)
            FROM jsonb_array_elements(?::jsonb) o
            """,job.projectId(),job.runId(),verified.toString());
    }

    @GetMapping("/api/v1/urban-objects/catalogues")
    Map<String,Object> catalogues(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,Authentication auth) {
        access.membership(projectId,auth,false);
        var rows=db.queryForList("SELECT r.id,a.manifest::text FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id JOIN control.run_artifact a ON a.run_id=r.id WHERE r.project_id=? AND r.aoi_version_id=? AND r.algorithm_id='URBAN_OBJECTS' AND j.state='SUCCEEDED' ORDER BY j.updated_at DESC LIMIT 50",projectId,aoiVersionId);
        return Map.of("items",rows.stream().map(r->Map.of("runId",r.get("id"),"aoiVersionId",aoiVersionId,"summary",jobs.parse((String)r.get("manifest")).path("result").path("summary"))).toList());
    }

    @GetMapping("/api/v1/urban-objects")
    Map<String,Object> objects(@RequestParam UUID projectId,@RequestParam UUID runId,@RequestParam(defaultValue="") String cursor,@RequestParam(defaultValue="50") int limit,@RequestParam(defaultValue="") String category,Authentication auth) {
        access.membership(projectId,auth,false);
        if (db.queryForObject("SELECT count(*) FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id WHERE r.id=? AND r.project_id=? AND r.algorithm_id='URBAN_OBJECTS' AND j.state='SUCCEEDED'",Integer.class,runId,projectId)!=1) throw new DomainError(404,"Published urban object catalogue not found");
        if ((!cursor.isEmpty() && !cursor.matches("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")) || limit<1 || limit>100 || !List.of("","BUILDING","SCHOOL","HOSPITAL","BUS_STOP","PARK","PEDESTRIAN_PATH","ROAD","OTHER").contains(category)) throw new DomainError(400,"Invalid catalogue page or category");
        var rows=db.queryForList("""
            SELECT id,source_id AS "sourceId",source_version AS "sourceVersion",
                   to_char(source_updated_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"') AS "sourceUpdatedAt",
                   timestamp_null_reason AS "timestampNullReason",categories::text,tags::text,
                   source_asset_id AS "sourceAssetId",source_run_id AS "sourceRunId",source_sha256 AS "sourceSha256",ST_AsGeoJSON(geom,15) geometry
            FROM therma.urban_object WHERE project_id=? AND run_id=? AND id>?::uuid AND (?='' OR categories ?? ?)
            ORDER BY id LIMIT ?
            """,projectId,runId,cursor.isEmpty()?"00000000-0000-0000-0000-000000000000":cursor,category,category,limit+1);
        boolean more=rows.size()>limit;if (more) rows=rows.subList(0,limit);
        for (var row:rows) for (String field:List.of("categories","tags","geometry")) row.put(field,jobs.parse((String)row.get(field)));
        Map<String,Object> page=new HashMap<>();page.put("items",rows);page.put("nextCursor",more?rows.getLast().get("id"):null);return page;
    }
}

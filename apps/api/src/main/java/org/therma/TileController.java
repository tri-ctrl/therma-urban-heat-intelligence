package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.net.*;
import java.net.http.*;
import java.time.Duration;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Authenticated immutable run access; private storage paths never reach clients. */
@RestController
class TileController {
    record Prepare(UUID projectId,UUID sourceRunId) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final JobController jobs;
    private final String token,url;
    private final HttpClient http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).followRedirects(HttpClient.Redirect.NEVER).build();
    private final java.util.concurrent.Semaphore slots=new java.util.concurrent.Semaphore(8,true);
    private final java.util.concurrent.Semaphore requests=new java.util.concurrent.Semaphore(32);
    TileController(JdbcTemplate db,ProjectAccess access,JobController jobs,@Value("${therma.catalog.token}") String token,@Value("${therma.tiles.url:http://tile-server:8001}") String url) {
        this.db=db;this.access=access;this.jobs=jobs;this.token=token;this.url=url;
    }
    @PostMapping("/api/v1/analysis/tiles/runs") @ResponseStatus(HttpStatus.ACCEPTED) @Transactional
    JobController.Job prepare(@RequestBody Prepare request,@RequestHeader(value="Idempotency-Key",defaultValue="") String key,Authentication auth) {
        if (request.projectId()==null) throw new DomainError(422,"Project is required");
        access.membership(request.projectId(),auth,true);access.lock(request.projectId());
        if (request.sourceRunId()==null || !key.matches("[A-Za-z0-9_-]{1,128}")) throw new DomainError(422,"Published LST run and Idempotency-Key required");
        var sources=db.queryForList("SELECT a.manifest::text FROM control.run_artifact a JOIN control.analysis_run r ON r.id=a.run_id JOIN control.job j ON j.run_id=r.id WHERE r.id=? AND r.project_id=? AND r.algorithm_id='LANDSAT_LST' AND j.state='SUCCEEDED'",String.class,request.sourceRunId(),request.projectId());
        if (sources.size()!=1) throw new DomainError(404,"Published source LST run not found");
        String hash=JobController.sha256(jobs.encode(request).getBytes(StandardCharsets.UTF_8));
        var existing=db.queryForList("SELECT id,request_hash FROM control.job WHERE project_id=? AND idempotency_key=?",request.projectId(),key);
        if (!existing.isEmpty()) {
            if (!hash.equals(existing.getFirst().get("request_hash"))) throw new DomainError(409,"Idempotency key already has a different request");
            return jobs.readJob((UUID)existing.getFirst().get("id"));
        }
        if (db.queryForObject("SELECT count(*) FROM control.job WHERE project_id=? AND state IN ('QUEUED','RUNNING','VALIDATING')",Integer.class,request.projectId())>=20) throw new DomainError(429,"Project has 20 active jobs");
        ObjectNode source=(ObjectNode)jobs.parse(sources.getFirst()),snapshot=source.deepCopy();
        snapshot.remove(List.of("result","jobId","runId","attempt","attemptId","createdAt"));
        snapshot.set("algorithm",jobs.parse("{\"id\":\"COG_PREPARE\",\"version\":\"1.0.0\"}"));
        snapshot.put("provider","COG").put("sourceRunId",request.sourceRunId().toString());
        snapshot.set("sourceSummary",source.path("result").path("observations").get(0));
        List<Map<String,Object>> inputs=new ArrayList<>();
        for (JsonNode asset:source.path("result").path("assets")) {
            if (!List.of("surface-temperature-c.tif","valid-land-fraction.tif","missing-reason.tif","grid-cells.json").contains(asset.path("asset").asText())) continue;
            var matches=db.queryForList("SELECT id,asset_name,sha256,byte_size,metadata::text FROM therma.acquired_asset WHERE project_id=? AND provider='LANDSAT_LST' AND asset_name=? AND sha256=?",request.projectId(),asset.path("asset").asText(),asset.path("sha256").asText());
            if (matches.size()!=1) throw new DomainError(422,"Source manifest asset is ambiguous or unregistered");
            var input=matches.getFirst();input.put("metadata",asset.path("metadata"));inputs.add(input);
        }
        if (inputs.size()!=4) throw new DomainError(422,"Source run has no complete immutable LST output set");
        snapshot.set("inputs",new com.fasterxml.jackson.databind.ObjectMapper().valueToTree(inputs));
        UUID run=UUID.randomUUID(),job=UUID.randomUUID();
        db.update("INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) VALUES (?,?,?,'COG_PREPARE','1.0.0',?::jsonb)",run,request.projectId(),UUID.fromString(snapshot.path("aoiVersionId").asText()),jobs.encode(snapshot));
        db.update("INSERT INTO control.job(id,project_id,run_id,idempotency_key,request_hash,state) VALUES (?,?,?,?,?,'QUEUED')",job,request.projectId(),run,key,hash);
        jobs.event(job);access.audit(request.projectId(),auth,"TILES_SUBMITTED",job);return jobs.readJob(job);
    }
    static void publishCells(JdbcTemplate db,JobController.Job job,JsonNode result) {
        JsonNode cells=result.path("gridCells");
        if (!cells.isArray() || cells.isEmpty() || cells.size()>2500) throw new DomainError(422,"Bounded scientific grid required");
        for (JsonNode c:cells) db.update("INSERT INTO therma.tile_cell(project_id,run_id,ordinal,cell_id,value,null_reason,valid_fraction,geom) VALUES (?,?,?,?,?,?,?,ST_MakeEnvelope(?,?,?, ?,32640))",job.projectId(),job.runId(),c.path("id").asInt(),c.path("cellId").asText(),c.path("value").isNull()?null:c.path("value").asDouble(),c.path("nullReason").isNull()?null:c.path("nullReason").asText(),c.path("validFraction").asDouble(),c.path("easting").asInt(),c.path("northing").asInt(),c.path("easting").asInt()+100,c.path("northing").asInt()+100);
    }
    @GetMapping("/api/v1/tiles/layers")
    Map<String,Object> layers(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,Authentication auth) {
        access.membership(projectId,auth,false);
        var rows=db.queryForList("SELECT r.id, a.manifest::text FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id JOIN control.run_artifact a ON a.run_id=r.id WHERE r.project_id=? AND r.aoi_version_id=? AND r.algorithm_id='COG_PREPARE' AND j.state='SUCCEEDED' ORDER BY j.updated_at DESC LIMIT 50",projectId,aoiVersionId);
        List<Map<String,Object>> items=new ArrayList<>();
        for (var row:rows) {
            JsonNode m=jobs.parse((String)row.get("manifest"));
            items.add(Map.of("runId",row.get("id"),"sourceRunId",m.path("sourceRunId").asText(),"aoiVersionId",aoiVersionId,"summary",m.path("result").path("summary"),"dataMode","REAL","reviewStatus","PENDING","legend",Map.of("minimum",20,"maximum",65,"unit","degree_Celsius","palette",List.of("#245a46","#d9cf73","#b53d2e")),"evidencePath","/runs/"+row.get("id")+"/manifest"));
        }
        return Map.of("items",items);
    }
    private void scope(UUID project,UUID run,Authentication auth) {
        access.membership(project,auth,false);
        if (db.queryForObject("SELECT count(*) FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id WHERE r.id=? AND r.project_id=? AND r.algorithm_id IN ('COG_PREPARE','VEGETATION') AND j.state='SUCCEEDED'",Integer.class,run,project)!=1) throw new DomainError(404,"Published tile run not found");
    }
    @GetMapping("/api/v1/tiles/cells")
    Map<String,Object> cells(@RequestParam UUID projectId,@RequestParam UUID runId,@RequestParam(defaultValue="0") int cursor,@RequestParam(defaultValue="50") int limit,Authentication auth) {
        scope(projectId,runId,auth);
        if (cursor<0 || limit<1 || limit>100) throw new DomainError(400,"Invalid cell page");
        var rows=db.queryForList("SELECT ordinal,cell_id,value,null_reason,valid_fraction FROM therma.tile_cell WHERE project_id=? AND run_id=? AND ordinal>? ORDER BY ordinal LIMIT ?",projectId,runId,cursor,limit+1);
        boolean more=rows.size()>limit;if (more) rows=rows.subList(0,limit);
        Map<String,Object> page=new HashMap<>();page.put("items",rows);page.put("nextCursor",more?rows.getLast().get("ordinal"):null);return page;
    }
    static void coordinates(int z,int x,int y) {
        if (z<0 || z>18 || x<0 || y<0 || x>=(1<<z) || y>=(1<<z)) throw new DomainError(400,"Invalid Web Mercator tile coordinates");
    }
    @GetMapping("/api/v1/tiles/{kind}/{z}/{x}/{y}")
    ResponseEntity<byte[]> tile(@PathVariable String kind,@PathVariable int z,@PathVariable int x,@PathVariable int y,@RequestParam UUID projectId,@RequestParam UUID runId,Authentication auth) {
        scope(projectId,runId,auth);coordinates(z,x,y);
        if (!List.of("raster","vector").contains(kind)) throw new DomainError(404,"Tile layer not found");
        if (!requests.tryAcquire()) throw new DomainError(429,"Tile capacity busy; retry");
        boolean acquired=false;
        try {
            if (!slots.tryAcquire(10,java.util.concurrent.TimeUnit.SECONDS)) throw new DomainError(429,"Tile render queue busy; retry");
            acquired=true;
            boolean vegetation="VEGETATION".equals(db.queryForObject("SELECT algorithm_id FROM control.analysis_run WHERE id=? AND project_id=?",String.class,runId,projectId));
            String path=kind.equals("raster")?(vegetation?"/vegetation/":"/cog/tiles/WebMercatorQuad/"):"/vector/";
            var request=java.net.http.HttpRequest.newBuilder(URI.create(url+path+z+"/"+x+"/"+y+(kind.equals("raster")?".png":"")+"?projectId="+projectId+"&runId="+runId)).timeout(Duration.ofSeconds(20)).version(HttpClient.Version.HTTP_1_1).header("X-Therma-Service-Token",token).GET().build();
            var response=http.send(request,HttpResponse.BodyHandlers.ofInputStream());byte[] body;
            try (var stream=response.body()) { body=stream.readNBytes(2097153); }
            if (response.statusCode()!=200 || body.length>2097152) throw new DomainError(503,"Tile unavailable; use the cell table and retry");
            return ResponseEntity.ok().header("Vary","Authorization").contentType(MediaType.parseMediaType(kind.equals("raster")?"image/png":"application/vnd.mapbox-vector-tile")).body(body);
        } catch (DomainError error) {throw error;}
        catch (InterruptedException error) {Thread.currentThread().interrupt();throw new DomainError(503,"Tile request interrupted");}
        catch (Exception error) {throw new DomainError(503,"Tile service unavailable");}
        finally {if (acquired) slots.release();requests.release();}
    }
}

package org.therma;

import com.fasterxml.jackson.databind.*;
import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.CacheControl;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Java owns durable state. Workers can only mutate a live, fenced attempt. */
@RestController
class JobController {
    record RunRequest(UUID projectId, UUID aoiVersionId, String algorithmId, String algorithmVersion, List<UUID> datasetIds, JsonNode config) {}
    record Job(UUID id, UUID projectId, UUID runId, String state, int attempt, int progress, String errorCode, String leaseUntil, String createdAt, String updatedAt, String dataMode, String reviewStatus) {
        @com.fasterxml.jackson.annotation.JsonProperty("jobId") public UUID jobId() { return id; }
    }
    record JobPage(List<Job> items, String nextCursor) {}
    record Claim(String workerId) {}
    record AcquisitionResult(UUID leaseToken, JsonNode result) {}
    record Update(UUID leaseToken, Integer progress, String phase, String errorCode, Boolean transientFailure) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final ObjectMapper json;
    private final String serviceToken, catalogUrl;
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).followRedirects(HttpClient.Redirect.NEVER).build();
    JobController(JdbcTemplate db, ProjectAccess access, ObjectMapper json, @Value("${therma.catalog.token}") String token, @Value("${therma.catalog.url}") String catalogUrl) {
        this.db=db; this.access=access; this.json=json; this.serviceToken=token; this.catalogUrl=catalogUrl;
    }
    String encode(Object value) {
        try { return json.writeValueAsString(value); } catch (Exception error) { throw new DomainError(422,"Invalid job metadata"); }
    }
    JsonNode parse(String value) {
        try { return json.readTree(value); } catch (Exception error) { throw new DomainError(503,"Stored job metadata unavailable"); }
    }
    static String sha256(byte[] bytes) {
        try { return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)); }
        catch (Exception error) { throw new IllegalStateException(error); }
    }
    private void internal(String token) {
        if (serviceToken.isBlank() || !MessageDigest.isEqual(serviceToken.getBytes(StandardCharsets.UTF_8),token.getBytes(StandardCharsets.UTF_8)))
            throw new DomainError(403,"Internal service authentication required");
    }
    private static final String SELECT="SELECT j.*,p.data_mode FROM control.job j JOIN control.project p ON p.id=j.project_id ";
    Job readJob(UUID id) {
        return db.queryForObject(SELECT+"WHERE j.id=?",(r,i)->new Job(r.getObject("id",UUID.class),r.getObject("project_id",UUID.class),r.getObject("run_id",UUID.class),r.getString("state"),r.getInt("attempt"),r.getInt("progress"),r.getString("error_code"),r.getTimestamp("lease_until")==null?null:r.getTimestamp("lease_until").toInstant().toString(),r.getTimestamp("created_at").toInstant().toString(),r.getTimestamp("updated_at").toInstant().toString(),r.getString("data_mode"),"PENDING"),id);
    }
    private Job scoped(UUID id, Authentication auth, boolean write, boolean lock) {
        var projects=db.queryForList("SELECT project_id FROM control.job WHERE id=?",UUID.class,id);
        if (projects.isEmpty()) throw new DomainError(404,"Job not found");
        try { access.membership(projects.getFirst(),auth,write); }
        catch (DomainError error) { if (error.status==404) throw new DomainError(404,"Job not found"); throw error; }
        if (lock) db.queryForObject("SELECT id FROM control.job WHERE id=? FOR UPDATE",UUID.class,id);
        return readJob(id);
    }
    void event(UUID id) {
        db.update("INSERT INTO control.job_event(job_id,payload) VALUES (?,?::jsonb)",id,encode(readJob(id)));
    }
    @PostMapping("/api/v1/analysis/runs") @ResponseStatus(HttpStatus.ACCEPTED) @Transactional
    Job submit(@RequestBody RunRequest request, @RequestHeader(value="Idempotency-Key",defaultValue="") String key, Authentication auth) {
        if (request.projectId()==null) throw new DomainError(422,"Project is required");
        access.membership(request.projectId(),auth,true);
        if (!key.matches("[A-Za-z0-9_-]{1,128}")) throw new DomainError(422,"Supply an Idempotency-Key of 1 to 128 letters, digits, underscores or hyphens");
        if (!"INPUT_AUDIT".equals(request.algorithmId()) || !"1.0.0".equals(request.algorithmVersion()) || request.config()==null || !request.config().isObject() || request.config().size()!=0)
            throw new DomainError(422,"Only INPUT_AUDIT 1.0.0 with an empty config is available; no scientific algorithm is enabled");
        if (request.aoiVersionId()==null || request.datasetIds()==null || request.datasetIds().isEmpty() || request.datasetIds().size()>8 || request.datasetIds().contains(null) || new HashSet<>(request.datasetIds()).size()!=request.datasetIds().size())
            throw new DomainError(422,"Supply an AOI version and 1 to 8 distinct dataset IDs");
        var ids=request.datasetIds().stream().sorted().toList();
        String requestHash=sha256(encode(List.of(request.projectId(),request.aoiVersionId(),request.algorithmId(),request.algorithmVersion(),ids)).getBytes(StandardCharsets.UTF_8));
        access.lock(request.projectId());
        var existing=db.queryForList("SELECT id,request_hash FROM control.job WHERE project_id=? AND idempotency_key=?",request.projectId(),key);
        if (!existing.isEmpty()) {
            if (!requestHash.equals(existing.getFirst().get("request_hash"))) throw new DomainError(409,"Idempotency key already used with a different request");
            return readJob((UUID)existing.getFirst().get("id"));
        }
        String mode=db.queryForObject("SELECT data_mode FROM control.project WHERE id=?",String.class,request.projectId());
        if (!"SYNTHETIC".equals(mode)) throw new DomainError(422,"INPUT_AUDIT is a SYNTHETIC orchestration diagnostic; real analysis is unavailable");
        if (db.queryForObject("SELECT count(*) FROM control.aoi_version v JOIN control.aoi a ON a.id=v.aoi_id WHERE v.id=? AND a.project_id=? AND NOT a.archived",Integer.class,request.aoiVersionId(),request.projectId())!=1)
            throw new DomainError(422,"Select an active AOI version from this project");
        if (db.queryForObject("SELECT count(*) FROM control.job WHERE project_id=? AND state IN ('QUEUED','RUNNING','VALIDATING')",Integer.class,request.projectId())>=20)
            throw new DomainError(429,"Project has 20 active jobs; retry later");
        List<JsonNode> inputs=new ArrayList<>();
        for (UUID id:ids) {
            var datasets=db.queryForList("SELECT id,expected_sha256,expected_bytes,profile::text,inspection::text FROM control.dataset WHERE id=? AND project_id=? AND state='READY'",id,request.projectId());
            if (datasets.isEmpty()) throw new DomainError(422,"Every input must be a READY dataset in this project");
            var d=datasets.getFirst();
            inputs.add(json.valueToTree(Map.of("datasetId",id,"sha256",d.get("expected_sha256"),"byteSize",d.get("expected_bytes"),"profile",parse((String)d.get("profile")),"inspection",parse((String)d.get("inspection")))));
        }
        var manifest=Map.of("schemaVersion",1,"dataMode",mode,"reviewStatus","PENDING","aoiVersionId",request.aoiVersionId(),"algorithm",Map.of("id","INPUT_AUDIT","version","1.0.0"),"inputs",inputs,"software",Map.of("worker","therma-worker/1.0.0","publication","control-api/1.0.0"),"limitations",List.of("SYNTHETIC orchestration diagnostic. Checks stored input bytes only; no scientific result or validation."));
        String snapshot=encode(manifest);
        if (snapshot.getBytes(StandardCharsets.UTF_8).length>524288) throw new DomainError(422,"Input metadata exceeds the 512 KiB job limit");
        UUID run=UUID.randomUUID(), job=UUID.randomUUID();
        db.update("INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) VALUES (?,?,?,'INPUT_AUDIT','1.0.0',?::jsonb)",run,request.projectId(),request.aoiVersionId(),snapshot);
        db.update("INSERT INTO control.job(id,project_id,run_id,idempotency_key,request_hash,state) VALUES (?,?,?,?,?,'QUEUED')",job,request.projectId(),run,key,requestHash);
        event(job); access.audit(request.projectId(),auth,"JOB_SUBMITTED",job);
        return readJob(job);
    }
    @GetMapping("/api/v1/jobs/{id}") Job read(@PathVariable UUID id,Authentication auth) { return scoped(id,auth,false,false); }
    @GetMapping("/api/v1/jobs") JobPage list(@RequestParam UUID projectId,@RequestParam(required=false) UUID cursor,@RequestParam(defaultValue="50") int limit,Authentication auth) {
        access.membership(projectId,auth,false);
        if (limit<1 || limit>100) throw new DomainError(400,"Limit must be between 1 and 100");
        var ids=db.queryForList("SELECT id FROM control.job WHERE project_id=? AND (?::uuid IS NULL OR id>?::uuid) ORDER BY id LIMIT ?",UUID.class,projectId,cursor,cursor,limit+1);
        boolean more=ids.size()>limit;
        var items=(more?ids.subList(0,limit):ids).stream().map(this::readJob).toList();
        return new JobPage(items,more?items.getLast().id().toString():null);
    }
    @PostMapping("/api/v1/jobs/{id}/cancel") @Transactional
    Job cancel(@PathVariable UUID id,Authentication auth) {
        Job job=scoped(id,auth,true,true);
        if (!List.of("SUCCEEDED","FAILED","CANCELLED").contains(job.state())) {
            db.update("UPDATE control.job SET state='CANCELLED',lease_token=NULL,lease_until=NULL,updated_at=now() WHERE id=?",id);
            event(id); access.audit(job.projectId(),auth,"JOB_CANCELLED",id);
        }
        return readJob(id);
    }
    @GetMapping(value="/api/v1/jobs/{id}/events",produces="text/event-stream")
    ResponseEntity<String> events(@PathVariable UUID id,@RequestHeader(value="Last-Event-ID",defaultValue="0") String after,Authentication auth) {
        scoped(id,auth,false,false);
        long cursor;
        try { cursor=Long.parseLong(after); if (cursor<0) throw new NumberFormatException(); } catch (NumberFormatException error) { throw new DomainError(400,"Invalid event cursor"); }
        var events=db.queryForList("SELECT id,payload::text FROM control.job_event WHERE job_id=? AND id>? ORDER BY id LIMIT 100",id,cursor);
        StringBuilder body=new StringBuilder("retry: 2000\n\n");
        for (var e:events) body.append("id: ").append(e.get("id")).append("\nevent: progress\ndata: ").append(e.get("payload")).append("\n\n");
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).header("X-Accel-Buffering","no").body(body.toString());
    }
    @GetMapping("/api/v1/runs/{id}/manifest") JsonNode manifest(@PathVariable UUID id,Authentication auth) {
        var jobs=db.queryForList("SELECT id FROM control.job WHERE run_id=?",UUID.class,id);
        if (jobs.isEmpty()) throw new DomainError(404,"Run manifest not found");
        try { scoped(jobs.getFirst(),auth,false,false); }
        catch (DomainError error) { if (error.status==404) throw new DomainError(404,"Run manifest not found"); throw error; }
        var artifacts=db.queryForList("SELECT manifest::text FROM control.run_artifact WHERE run_id=?",String.class,id);
        if (artifacts.isEmpty()) throw new DomainError(409,"No verified manifest has been published");
        return parse(artifacts.getFirst());
    }
    /** Reap bounded batches under row locks, avoiding competing workers' rows. */
    private void recoverExpired() {
        var expired=db.queryForList("SELECT id FROM control.job WHERE state IN ('RUNNING','VALIDATING') AND lease_until<=now() ORDER BY lease_until LIMIT 50 FOR UPDATE SKIP LOCKED",UUID.class);
        for (UUID id:expired) failAttempt(id,"LEASE_EXPIRED",true);
    }
    private void failAttempt(UUID id,String code,boolean retry) {
        Job job=readJob(id);
        boolean queued=retry && job.attempt()<3;
        db.update("UPDATE control.job SET state=?,error_code=?,lease_token=NULL,lease_until=NULL,progress=0,available_at=now()+(? * interval '1 second'),updated_at=now() WHERE id=?",queued?"QUEUED":"FAILED",code,5*(1 << Math.max(0,job.attempt()-1))+java.util.concurrent.ThreadLocalRandom.current().nextInt(3),id);
        event(id);
    }
    @PostMapping("/internal/jobs/claim") @Transactional
    ResponseEntity<?> claim(@RequestHeader(value="X-Therma-Service-Token",defaultValue="") String token,@RequestBody Claim request) {
        internal(token);
        if (request.workerId()==null || !request.workerId().matches("[A-Za-z0-9_-]{1,100}")) throw new DomainError(422,"Invalid worker identifier");
        recoverExpired();
        var ids=db.queryForList("SELECT id FROM control.job WHERE state='QUEUED' AND available_at<=now() ORDER BY available_at,created_at,id LIMIT 1 FOR UPDATE SKIP LOCKED",UUID.class);
        if (ids.isEmpty()) return ResponseEntity.noContent().build();
        UUID id=ids.getFirst(), fence=UUID.randomUUID();
        db.update("UPDATE control.job SET state='RUNNING',attempt=attempt+1,progress=0,error_code=NULL,lease_token=?,worker_id=?,lease_until=now()+interval '120 seconds',updated_at=now() WHERE id=?",fence,request.workerId(),id);
        event(id);
        Job job=readJob(id);
        return ResponseEntity.ok(Map.of("job",job,"leaseToken",fence,"heartbeatSeconds",30,"manifestBody",manifestBody(job,fence)));
    }
    private String manifestBody(Job job,UUID fence) {
        var node=(com.fasterxml.jackson.databind.node.ObjectNode)parse(db.queryForObject("SELECT input_manifest::text FROM control.analysis_run WHERE id=?",String.class,job.runId()));
        node.put("jobId",job.id().toString()); node.put("runId",job.runId().toString()); node.put("attempt",job.attempt()); node.put("attemptId",fence.toString()); node.put("createdAt",job.createdAt());
        return encode(node);
    }
    private Job live(UUID id,UUID fence) {
        if (fence==null) throw new DomainError(422,"Attempt lease token is required");
        var ids=db.queryForList("SELECT id FROM control.job WHERE id=? AND lease_token=? AND lease_until>clock_timestamp() AND state IN ('RUNNING','VALIDATING') FOR UPDATE",UUID.class,id,fence);
        if (ids.isEmpty()) throw new DomainError(409,"Attempt is expired, cancelled or no longer owns the lease");
        return readJob(id);
    }
    @PostMapping("/internal/jobs/{id}/heartbeat") @Transactional
    Job heartbeat(@PathVariable UUID id,@RequestHeader(value="X-Therma-Service-Token",defaultValue="") String token,@RequestBody Update update) {
        internal(token); Job job=live(id,update.leaseToken());
        if (update.progress()==null || update.progress()<job.progress() || update.progress()>99 || !List.of("RUNNING","VALIDATING").contains(update.phase()==null?"":update.phase()) || job.state().equals("VALIDATING") && !"VALIDATING".equals(update.phase()))
            throw new DomainError(422,"Progress must be monotonic from 0 to 99 within the current attempt");
        db.update("UPDATE control.job SET progress=?,state=?,lease_until=now()+interval '120 seconds',updated_at=now() WHERE id=?",update.progress(),update.phase(),id);
        if (update.progress()!=job.progress() || !update.phase().equals(job.state())) event(id);
        return readJob(id);
    }
    @PostMapping("/internal/jobs/{id}/fail") @Transactional
    Job fail(@PathVariable UUID id,@RequestHeader(value="X-Therma-Service-Token",defaultValue="") String token,@RequestBody Update update) {
        internal(token); live(id,update.leaseToken());
        if (!List.of("INPUT_INVALID","STORAGE_UNAVAILABLE","WORKER_ERROR").contains(update.errorCode()==null?"":update.errorCode()) || update.transientFailure()==null)
            throw new DomainError(422,"Supply a supported failure code and retry classification");
        failAttempt(id,update.errorCode(),update.transientFailure() && !update.errorCode().equals("INPUT_INVALID"));
        return readJob(id);
    }
    @PostMapping("/internal/jobs/{id}/acquisition-result") @Transactional
    Map<String,String> acquired(@PathVariable UUID id,@RequestHeader(value="X-Therma-Service-Token",defaultValue="") String token,@RequestBody AcquisitionResult update) {
        internal(token); Job job=live(id,update.leaseToken());
        var snapshot=(com.fasterxml.jackson.databind.node.ObjectNode)parse(db.queryForObject("SELECT input_manifest::text FROM control.analysis_run WHERE id=?",String.class,job.runId()));
        if (!List.of("ACQUIRE","LANDSAT_LST","COG_PREPARE","VEGETATION","HOTSPOT_PERSISTENCE","URBAN_OBJECTS","POPULATION").contains(snapshot.path("algorithm").path("id").asText()) || !job.state().equals("RUNNING")) throw new DomainError(409,"Only a live acquisition can stage results");
        JsonNode result=update.result();
        if (result==null || !result.isObject() || !result.path("dataMode").asText().equals("REAL") || !result.path("reviewStatus").asText().equals("PENDING") || !result.path("provider").equals(snapshot.path("provider")) || !result.path("assets").isArray() || result.path("assets").size()>150 || encode(result).length()>450000) throw new DomainError(422,"Invalid acquisition result");
        for (JsonNode asset:result.path("assets")) {
            if (!asset.path("sha256").asText().matches("[0-9a-f]{64}") || asset.path("byteSize").asLong()<=0 || asset.path("byteSize").asLong()>629145600 || !asset.path("storageVerified").asBoolean() || !asset.path("provider").equals(snapshot.path("provider"))) throw new DomainError(422,"Invalid acquired asset");
            for (String field:List.of("collection","itemId","asset")) if (asset.path(field).asText().isBlank() || asset.path(field).asText().length()>(field.equals("itemId")?200:100)) throw new DomainError(422,"Invalid source identity");
        }
        snapshot.set("result",result);
        db.update("UPDATE control.analysis_run SET input_manifest=?::jsonb WHERE id=?",encode(snapshot),job.runId());
        return Map.of("manifestBody",manifestBody(job,update.leaseToken()));
    }
    @PostMapping("/internal/jobs/{id}/publish") @Transactional
    Job publish(@PathVariable UUID id,@RequestHeader(value="X-Therma-Service-Token",defaultValue="") String token,@RequestBody Update update) {
        internal(token); Job job=live(id,update.leaseToken());
        if (!job.state().equals("VALIDATING")) throw new DomainError(409,"Validate outputs before publication");
        String body=manifestBody(job,update.leaseToken());
        byte[] bytes=body.getBytes(StandardCharsets.UTF_8);
        String hash=sha256(bytes);
        JsonNode verification;
        boolean urbanObjects=parse(body).path("algorithm").path("id").asText().equals("URBAN_OBJECTS");
        try {
            var request=HttpRequest.newBuilder(URI.create(catalogUrl.replace("/internal/catalog",parse(body).path("algorithm").path("id").asText().equals("POPULATION")?"/internal/population/verify":"/internal/artifacts/verify"))).timeout(Duration.ofSeconds(60)).header("X-Therma-Service-Token",serviceToken).header("Content-Type","application/json")
                .POST(HttpRequest.BodyPublishers.ofString(encode(Map.of("projectId",job.projectId(),"runId",job.runId(),"attemptId",update.leaseToken(),"sha256",hash,"byteSize",bytes.length)))).build();
            var response=http.send(request,HttpResponse.BodyHandlers.ofInputStream());
            int responseLimit=urbanObjects?16777216:4096;
            byte[] result; try(var stream=response.body()) { result=stream.readNBytes(responseLimit+1); }
            if (response.statusCode()!=200 || result.length>responseLimit) throw new DomainError(503,"Staged verification response unavailable");
            verification=parse(new String(result,StandardCharsets.UTF_8));
            if (!verification.path("verified").asBoolean()) throw new DomainError(503,"Staged manifest is unavailable or failed byte verification");
        } catch (DomainError error) { throw error; }
        catch (InterruptedException error) { Thread.currentThread().interrupt(); throw new DomainError(503,"Artifact verification interrupted"); }
        catch (Exception error) { throw new DomainError(503,"Artifact verification unavailable"); }
        // Verification may take time. Check wall-clock expiry again while holding the row lock.
        if (!db.queryForObject("SELECT lease_until>clock_timestamp() FROM control.job WHERE id=?",Boolean.class,id)) throw new DomainError(409,"Attempt expired during verification");
        JsonNode manifest=parse(body);
        if (List.of("ACQUIRE","LANDSAT_LST","COG_PREPARE","VEGETATION","HOTSPOT_PERSISTENCE","URBAN_OBJECTS","POPULATION").contains(manifest.path("algorithm").path("id").asText())) {
            if (!manifest.has("result")) throw new DomainError(409,"Acquisition output is required");
            for (JsonNode asset:manifest.path("result").path("assets")) {
                db.update("INSERT INTO therma.acquired_asset(id,project_id,run_id,provider,collection_id,item_id,asset_name,sha256,byte_size,metadata) VALUES (?,?,?,?,?,?,?,?,?,?::jsonb) ON CONFLICT (project_id,provider,collection_id,item_id,asset_name,sha256) DO NOTHING",UUID.randomUUID(),job.projectId(),job.runId(),asset.path("provider").asText(),asset.path("collection").asText(),asset.path("itemId").asText(),asset.path("asset").asText(),asset.path("sha256").asText(),asset.path("byteSize").asLong(),encode(asset.path("metadata")));
            }
        }
        if (manifest.path("algorithm").path("id").asText().equals("COG_PREPARE")) TileController.publishCells(db,job,manifest.path("result"));
        if (manifest.path("algorithm").path("id").asText().equals("VEGETATION")) VegetationController.publishCells(db,job,manifest.path("result"));
        if (manifest.path("algorithm").path("id").asText().equals("HOTSPOT_PERSISTENCE")) HotspotController.publishCells(db,job,manifest.path("result"));
        if (urbanObjects) UrbanObjectController.publishObjects(db,job,verification.path("objects"),manifest.path("result").path("summary"));
        db.update("INSERT INTO control.run_artifact(id,run_id,lease_token,sha256,byte_size,manifest) VALUES (?,?,?,?,?,?::jsonb)",UUID.randomUUID(),job.runId(),update.leaseToken(),hash,bytes.length,body);
        db.update("UPDATE control.job SET state='SUCCEEDED',progress=100,lease_token=NULL,lease_until=NULL,updated_at=now() WHERE id=?",id);
        event(id);
        return readJob(id);
    }
}

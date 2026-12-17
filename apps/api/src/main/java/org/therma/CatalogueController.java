package org.therma;

import com.fasterxml.jackson.databind.*;
import java.net.*;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.*;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/datasets")
class CatalogueController {
    record UploadRequest(UUID projectId, String filename, String sha256, long byteSize, JsonNode profile) {}
    record Dataset(UUID id, UUID projectId, String filename, String sha256, long byteSize, JsonNode profile,
                   String state, JsonNode inspection, String failureReason, String createdAt, String dataMode, String reviewStatus) {}
    record DatasetPage(List<Dataset> items, String nextCursor) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final ObjectMapper json;
    private final String endpoint, serviceToken;
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).followRedirects(HttpClient.Redirect.NEVER).build();
    CatalogueController(JdbcTemplate db, ProjectAccess access, ObjectMapper json, @Value("${therma.catalog.url}") String endpoint, @Value("${therma.catalog.token}") String token) {
        this.db=db; this.access=access; this.json=json; this.endpoint=endpoint; this.serviceToken=token;
    }
    private static final String SELECT = "SELECT d.*,p.data_mode FROM control.dataset d JOIN control.project p ON p.id=d.project_id ";
    private Dataset mapRow(java.sql.ResultSet r, int i) throws java.sql.SQLException {
        try { return new Dataset(r.getObject("id",UUID.class),r.getObject("project_id",UUID.class),r.getString("filename"),r.getString("expected_sha256"),r.getLong("expected_bytes"),json.readTree(r.getString("profile")),r.getString("state"),r.getString("inspection")==null?null:json.readTree(r.getString("inspection")),r.getString("failure_reason"),r.getTimestamp("created_at").toInstant().toString(),r.getString("data_mode"),"PENDING"); }
        catch (Exception e) { throw new java.sql.SQLException("Invalid stored dataset metadata",e); }
    }
    private JsonNode service(String method,String path,byte[] body,Map<String,String> headers) {
        if (serviceToken.isBlank()) throw new DomainError(503,"Catalogue service authentication is unavailable");
        try {
            var builder=HttpRequest.newBuilder(URI.create(endpoint+path)).timeout(Duration.ofSeconds(40)).header("X-Therma-Service-Token",serviceToken)
                .method(method,HttpRequest.BodyPublishers.ofByteArray(body));
            headers.forEach(builder::header);
            var response=http.send(builder.build(),HttpResponse.BodyHandlers.ofInputStream());
            byte[] bytes;
            try (var input=response.body()) { bytes=input.readNBytes(65537); }
            if (bytes.length>65536) throw new DomainError(503,"Catalogue response exceeded its limit");
            if (response.statusCode()!=200) {
                if (response.statusCode()==422 || response.statusCode()==413) throw new DomainError(response.statusCode(),"Upload bytes or mapping metadata failed validation");
                throw new DomainError(503,"Catalogue validation or private storage unavailable");
            }
            return json.readTree(bytes);
        } catch (DomainError e) { throw e; }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); throw new DomainError(503,"Catalogue request interrupted"); }
        catch (Exception e) { throw new DomainError(503,"Catalogue validation or private storage unavailable"); }
    }
    private byte[] encode(Object value) {
        try { return json.writeValueAsBytes(value); } catch (Exception e) { throw new DomainError(422,"Invalid catalogue metadata"); }
    }
    private Dataset getScoped(UUID id, Authentication auth, boolean write, boolean lock) {
        // Read the project key only, then check membership before returning any metadata.
        List<UUID> projects=db.queryForList("SELECT project_id FROM control.dataset WHERE id=?",UUID.class,id);
        if (projects.isEmpty()) throw new DomainError(404,"Dataset not found");
        UUID project=projects.getFirst();
        try { access.membership(project,auth,write); }
        catch (DomainError error) { if (error.status==404) throw new DomainError(404,"Dataset not found"); throw error; }
        if (lock) db.queryForObject("SELECT id FROM control.dataset WHERE id=? AND project_id=? FOR UPDATE",UUID.class,id,project);
        return db.queryForObject(SELECT+"WHERE d.id=? AND d.project_id=?",this::mapRow,id,project);
    }
    @PostMapping("/upload") @ResponseStatus(HttpStatus.CREATED) @Transactional
    Dataset initiate(@RequestBody UploadRequest request, Authentication auth) {
        if (request.projectId()==null) throw new DomainError(422,"Project is required");
        access.membership(request.projectId(),auth,true);
        if (request.filename()==null || !request.filename().matches("[A-Za-z0-9][A-Za-z0-9_. -]{0,159}") || !request.filename().toLowerCase(Locale.ROOT).matches(".*\\.(tif|tiff|geojson|json|gpkg|zip|csv)")) throw new DomainError(422,"Use a supported plain filename");
        if (request.sha256()==null || !request.sha256().matches("[0-9a-f]{64}") || request.byteSize()<1 || request.byteSize()>33554432) throw new DomainError(422,"Supply SHA-256 and a byte size from 1 byte to 32 MiB");
        JsonNode profile=service("POST","/profile",encode(request.profile()),Map.of("Content-Type","application/json"));
        UUID id=UUID.randomUUID();
        db.update("INSERT INTO control.dataset(id,project_id,filename,expected_sha256,expected_bytes,profile,state) VALUES (?,?,?,?,?,?::jsonb,'AWAITING_UPLOAD')",id,request.projectId(),request.filename(),request.sha256(),request.byteSize(),profile.toString());
        access.audit(request.projectId(),auth,"UPLOAD_INITIATED",id);
        return getScoped(id,auth,false,false);
    }
    @PutMapping(value="/{id}/content", consumes="application/octet-stream") @Transactional
    Dataset content(@PathVariable UUID id,@RequestBody byte[] bytes,Authentication auth) {
        Dataset dataset=getScoped(id,auth,true,true);
        if (!dataset.state().equals("AWAITING_UPLOAD")) throw new DomainError(409,"Original bytes are immutable after upload");
        if (bytes.length!=dataset.byteSize()) throw new DomainError(422,"Content length does not match upload metadata");
        service("PUT","/"+dataset.projectId()+"/"+id+"/content",bytes,Map.of("Content-Type","application/octet-stream","X-Content-SHA256",dataset.sha256(),"X-Content-Bytes",Long.toString(dataset.byteSize())));
        db.update("UPDATE control.dataset SET state='STORED',updated_at=now() WHERE id=? AND project_id=?",id,dataset.projectId());
        access.audit(dataset.projectId(),auth,"ORIGINAL_STORED",id);
        return getScoped(id,auth,false,false);
    }
    @PostMapping("/{id}/finalize") @Transactional
    Dataset finalizeUpload(@PathVariable UUID id,Authentication auth) {
        Dataset dataset=getScoped(id,auth,true,true);
        if (List.of("READY","REJECTED").contains(dataset.state())) return dataset;
        if (!dataset.state().equals("STORED")) throw new DomainError(409,"Upload original bytes before finalizing");
        JsonNode result=service("POST","/"+dataset.projectId()+"/"+id+"/inspect",encode(Map.of("filename",dataset.filename(),"profile",dataset.profile(),"sha256",dataset.sha256(),"byteSize",dataset.byteSize())),Map.of("Content-Type","application/json"));
        boolean ready=result.path("structuralStatus").asText().equals("READY");
        if (ready && (!result.path("sha256").asText().equals(dataset.sha256()) || result.path("byteSize").asLong()!=dataset.byteSize())) throw new DomainError(503,"Inspection lineage did not match stored original");
        String reason=ready?null:result.path("failureReason").asText("Structural inspection rejected the input");
        if (reason!=null && reason.length()>500) reason="Structural inspection rejected the input";
        db.update("UPDATE control.dataset SET state=?,inspection=?::jsonb,failure_reason=?,updated_at=now() WHERE id=? AND project_id=?",ready?"READY":"REJECTED",result.toString(),reason,id,dataset.projectId());
        access.audit(dataset.projectId(),auth,ready?"INPUT_INSPECTED":"INPUT_REJECTED",id);
        return getScoped(id,auth,false,false);
    }
    @GetMapping("/{id}")
    Dataset read(@PathVariable UUID id,Authentication auth) { return getScoped(id,auth,false,false); }
    @GetMapping
    DatasetPage list(@RequestParam UUID projectId,@RequestParam(required=false) UUID cursor,@RequestParam(defaultValue="50") int limit,Authentication auth) {
        access.membership(projectId,auth,false);
        if (limit<1 || limit>100) throw new DomainError(400,"Limit must be between 1 and 100");
        List<Dataset> values=db.query(SELECT+"WHERE d.project_id=? AND (?::uuid IS NULL OR d.id>?::uuid) ORDER BY d.id LIMIT ?",this::mapRow,projectId,cursor,cursor,limit+1);
        boolean more=values.size()>limit; List<Dataset> items=more?values.subList(0,limit):values;
        return new DatasetPage(items,more?items.getLast().id().toString():null);
    }
}

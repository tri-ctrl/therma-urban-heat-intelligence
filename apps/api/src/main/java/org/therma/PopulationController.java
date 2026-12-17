package org.therma;

import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

/** Fixed licensed source, exact study authorization, bounded descriptive local research only. */
@RestController
class PopulationController {
    record Query(UUID projectId,UUID aoiVersionId,UUID populationRunId,JsonNode geometry,
        UUID thermalRunId,String thermalCellId,UUID opticalRunId,UUID catalogueRunId,String objectId,int bufferMeters,String purpose) {}
    private final JdbcTemplate db;private final StudyController study;private final PublishedEvidence evidence;private final JobController jobs;
    private final String token,scienceUrl,tileUrl;
    private final HttpClient http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).followRedirects(HttpClient.Redirect.NEVER).build();
    private final java.util.concurrent.Semaphore requests=new java.util.concurrent.Semaphore(8,true);
    PopulationController(JdbcTemplate db,StudyController study,PublishedEvidence evidence,JobController jobs,
        @Value("${therma.catalog.token}") String token,@Value("${therma.catalog.url}") String catalogUrl,
        @Value("${therma.tiles.url:http://tile-server:8001}") String tileUrl) {
        this.db=db;this.study=study;this.evidence=evidence;this.jobs=jobs;this.token=token;
        this.scienceUrl=catalogUrl.replace("/internal/catalog","/internal/population");this.tileUrl=tileUrl;
    }
    static JsonNode product() {
        try(var in=PopulationController.class.getResourceAsStream("/population-source-v1.json")) {return new ObjectMapper().readTree(in);}
        catch(Exception e) {throw new IllegalStateException("Population source metadata unavailable",e);}
    }
    static void localPurpose(String purpose) {
        if(purpose!=null && !purpose.equals("RESEARCH")) throw new DomainError(409,"Population distribution/export disabled: product-specific CC BY/ODbL applicability unresolved; scientific and operational release remain restricted");
    }
    private AnalyticalProductPolicy.Source source(UUID project,UUID aoi,UUID run,Authentication auth) {
        if(project==null || aoi==null || run==null) throw new DomainError(422,"Exact project, AOI and population publication required");
        study.scope(project,aoi,auth);var s=evidence.source(project,aoi,run,"POPULATION");
        if(!s.manifest().path("algorithm").path("version").asText().equals("1.1.0") || !s.manifest().path("product").equals(product())) throw new DomainError(409,"Population product licence/version differs");
        return s;
    }
    @GetMapping("/api/v1/population/datasets")
    Map<String,Object> datasets(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,Authentication auth) {
        study.scope(projectId,aoiVersionId,auth);
        var rows=db.queryForList("SELECT r.id,a.manifest::text,a.sha256 FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id JOIN control.run_artifact a ON a.run_id=r.id JOIN control.project p ON p.id=r.project_id WHERE r.project_id=? AND r.aoi_version_id=? AND r.algorithm_id='POPULATION' AND r.algorithm_version='1.1.0' AND p.data_mode='REAL' AND j.state='SUCCEEDED' ORDER BY j.updated_at DESC LIMIT 20",projectId,aoiVersionId);
        var items=new ArrayList<Map<String,Object>>();
        for(var row:rows) items.add(Map.of("runId",row.get("id"),"aoiVersionId",aoiVersionId,"manifestSha256",row.get("sha256"),"summary",jobs.parse((String)row.get("manifest")).path("result").path("summary"),"product",product(),"dataMode","REAL","reviewStatus","PENDING","exportAllowed",false));
        return Map.of("items",items,"unavailableReason",items.isEmpty()?"NO_PUBLISHED_POPULATION_SOURCE":"","restriction",product().path("restrictionReason"));
    }
    @PostMapping("/api/v1/population/summaries")
    JsonNode summary(@RequestBody Query q,Authentication auth) {
        var source=source(q.projectId(),q.aoiVersionId(),q.populationRunId(),auth);localPurpose(q.purpose());
        if(!Set.of(0,100,300,500).contains(q.bufferMeters())) throw new DomainError(422,"Context buffer must be0/100/300/500metres");
        String requested=db.queryForObject("SELECT ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM control.aoi_version WHERE id=? AND project_id=?",String.class,q.aoiVersionId(),q.projectId());
        Object facility=null;
        if(q.geometry()!=null) {
            QueryGeometry.validate(q.geometry(),0);
            if(!q.geometry().path("type").asText().equals("Polygon")) throw new DomainError(422,"Population geographic selection requires a polygon");
            requested=db.queryForObject("SELECT ST_AsGeoJSON(ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(?),4326),6933),15)",String.class,q.geometry().toString());
        }
        if(q.thermalCellId()!=null && !q.thermalCellId().isBlank()) {
            if(q.geometry()!=null || q.objectId()!=null || q.thermalRunId()==null || q.thermalCellId().length()>100) throw new DomainError(422,"Choose one geographic support and exact thermal publication");
            evidence.source(q.projectId(),q.aoiVersionId(),q.thermalRunId(),"COG_PREPARE");
            var rows=db.queryForList("SELECT ST_AsGeoJSON(ST_Transform(geom,6933),15) geometry FROM therma.tile_cell WHERE project_id=? AND run_id=? AND cell_id=?",q.projectId(),q.thermalRunId(),q.thermalCellId());
            if(rows.size()!=1) throw new DomainError(404,"Selected thermal cell unavailable");requested=(String)rows.getFirst().get("geometry");
        }
        if(q.objectId()!=null && !q.objectId().isBlank()) {
            if(q.geometry()!=null || q.catalogueRunId()==null || q.objectId().length()>100) throw new DomainError(422,"Exact selected facility catalogue required");
            var catalogue=evidence.source(q.projectId(),q.aoiVersionId(),q.catalogueRunId(),"URBAN_OBJECTS");
            UUID object;try {object=UUID.fromString(q.objectId());}catch(Exception e){throw new DomainError(422,"Stable mapped facility identity required");}
            var rows=db.queryForList("SELECT id,source_id,categories::text,tags::text,source_updated_at,timestamp_null_reason,source_sha256,ST_AsGeoJSON(ST_Transform(CASE WHEN ?>0 THEN ST_Buffer(ST_Transform(geom,32640),?) ELSE ST_Transform(geom,32640) END,6933),15) geometry FROM therma.urban_object WHERE project_id=? AND run_id=? AND id=?",q.bufferMeters(),q.bufferMeters(),q.projectId(),q.catalogueRunId(),object);
            if(rows.size()!=1) throw new DomainError(404,"Selected mapped facility unavailable");
            var f=rows.getFirst();requested=(String)f.remove("geometry");for(String key:List.of("tags","categories"))f.put(key,jobs.parse((String)f.get(key)));
            f.put("catalogueRunId",q.catalogueRunId());f.put("catalogueManifestSha256",catalogue.manifestSha256());f.put("sourceSummary",catalogue.manifest().path("result").path("summary"));
            f.put("occupancy",null);f.put("occupancyNullReason","MAPPED_LOCATION_DOES_NOT_ESTABLISH_OCCUPANCY_OR_MEDICAL_VULNERABILITY");facility=f;
        }
        String region="WITH r AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom,ST_Transform(a.geom,6933) aoi FROM control.aoi_version a WHERE a.id=? AND a.project_id=?) ";
        var support=db.queryForMap(region+"SELECT ST_IsValid(geom) valid,ST_Area(geom) requested_area,ST_CoveredBy(ST_Transform(geom,32640),ST_Buffer(ST_Transform(aoi,32640),5000)) nearby,ST_Area(ST_Intersection(geom,aoi)) supported_area,ST_AsGeoJSON(ST_Transform(ST_Intersection(geom,aoi),4326),15) geometry FROM r",requested,q.aoiVersionId(),q.projectId());
        double requestedArea=((Number)support.get("requested_area")).doubleValue(),supportedArea=((Number)support.get("supported_area")).doubleValue();
        if(!Boolean.TRUE.equals(support.get("valid")) || !Boolean.TRUE.equals(support.get("nearby")) || requestedArea<=0 || requestedArea>25000000) throw new DomainError(422,"Valid positive-area support required, at most25km² within5km of AOI; buffer a point/line facility");
        if(supportedArea<=0) {
            var unavailable=new ObjectMapper().createObjectNode();unavailable.putNull("estimatedPopulationOnValidSupport").putNull("residentialPopulationProxy").putNull("knownContribution").put("nullReason","OUTSIDE_AUTHORIZED_AOI").put("requestedAreaM2",requestedArea).put("supportedAreaM2",0).put("validCoverageFraction",0);unavailable.set("sourceProduct",product());return unavailable;
        }
        List<Map<String,Object>> thermal=null;JsonNode thermalSource=null;
        if(q.thermalRunId()!=null) {
            var ts=evidence.source(q.projectId(),q.aoiVersionId(),q.thermalRunId(),"COG_PREPARE");thermalSource=ts.manifest().path("result").path("summary");
            thermal=db.queryForList("SELECT cell_id id,value,ST_AsGeoJSON(geom,15) geometry FROM therma.tile_cell WHERE project_id=? AND run_id=? ORDER BY ordinal LIMIT 2501",q.projectId(),q.thermalRunId());
            if(thermal.size()>2500) throw new DomainError(422,"Thermal support exceeds2500cells");for(var t:thermal){t.put("geometry",jobs.parse((String)t.get("geometry")));t.put("crs","EPSG:32640");}
        }
        JsonNode manifest=source.manifest();JsonNode asset=null;
        for(var a:manifest.path("result").path("assets"))if(a.path("asset").asText().equals("population-count-cog.tif"))asset=a;
        if(asset==null)throw new DomainError(409,"Population native raster unavailable");
        var body=new LinkedHashMap<String,Object>();body.put("projectId",q.projectId());body.put("asset",asset);body.put("geometry",jobs.parse((String)support.get("geometry")));body.put("thermal",thermal);body.put("nativeWindow",manifest.path("result").path("summary").path("nativeWindow"));
        var result=(ObjectNode)call(scienceUrl+"/summary",body);
        result.put("populationAreaCrs","EPSG:6933").put("aoiSupportAreaCrs","EPSG:6933");
        result.put("populationRunId",q.populationRunId().toString()).put("populationManifestSha256",source.manifestSha256()).put("selectionRequestedAreaM2",requestedArea).put("aoiSupportedAreaM2",supportedArea).put("aoiCoverageFraction",supportedArea/requestedArea);
        if(supportedArea/requestedArea<1-1e-9) {result.putNull("residentialPopulationProxy").putNull("densityPerKm2WholeSelection").put("nullReason","PARTIAL_AUTHORIZED_AOI_SUPPORT");}
        result.set("geographicSupport",jobs.parse((String)support.get("geometry")));result.set("facility",new ObjectMapper().valueToTree(facility));result.set("thermalSource",thermalSource==null?new ObjectMapper().nullNode():thermalSource);
        if(q.thermalRunId()!=null) result.put("thermalRunId",q.thermalRunId().toString());
        if(q.opticalRunId()!=null) {
            var optical=evidence.source(q.projectId(),q.aoiVersionId(),q.opticalRunId(),"VEGETATION");
            if(facility==null) {result.putNull("vegetationContext").put("opticalContextNullReason","NDVI_SPATIAL_CONTEXT_REQUIRES_SELECTED_FACILITY");}
            else {
            var context=db.queryForMap("WITH g AS (SELECT ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(?),4326),32640) geom),c AS (SELECT t.value,ST_Area(ST_Intersection(t.geom,g.geom)) area FROM therma.tile_cell t CROSS JOIN g WHERE t.project_id=? AND t.run_id=? AND ST_Intersects(t.geom,g.geom)) SELECT sum(value*area)/NULLIF(sum(area) FILTER(WHERE value IS NOT NULL),0) AS mean_ndvi,sum(area) FILTER(WHERE value IS NOT NULL) AS valid_area_m2 FROM c",support.get("geometry"),q.projectId(),q.opticalRunId());
            context.put("nullReason",context.get("mean_ndvi")==null?"NO_VALID_OPTICAL_SUPPORT":null);
            result.set("vegetationContext",new ObjectMapper().valueToTree(context));
            }
            result.set("opticalSource",optical.manifest().path("result").path("summary"));
        }
        return result;
    }
    private JsonNode call(String url,Object body) {
        if(!requests.tryAcquire())throw new DomainError(429,"Population capacity busy; retry");
        try {
            var request=java.net.http.HttpRequest.newBuilder(URI.create(url)).timeout(Duration.ofSeconds(30)).header("X-Therma-Service-Token",token).header("Content-Type","application/json").POST(java.net.http.HttpRequest.BodyPublishers.ofString(jobs.encode(body))).build();
            var response=http.send(request,HttpResponse.BodyHandlers.ofInputStream());byte[] raw;try(var in=response.body()){raw=in.readNBytes(2097153);}
            if(raw.length>2097152)throw new DomainError(503,"Population response exceeds bounded size");
            if(response.statusCode()==422)throw new DomainError(422,"Population geometry/source is unsupported");
            if(response.statusCode()!=200)throw new DomainError(503,"Population source unavailable; retry");return jobs.parse(new String(raw,StandardCharsets.UTF_8));
        }catch(DomainError e){throw e;}catch(InterruptedException e){Thread.currentThread().interrupt();throw new DomainError(503,"Population request interrupted");}catch(Exception e){throw new DomainError(503,"Population service unavailable");}finally{requests.release();}
    }
    @GetMapping("/api/v1/population/tiles/{kind}/{z}/{x}/{y}")
    ResponseEntity<byte[]> tile(@PathVariable String kind,@PathVariable int z,@PathVariable int x,@PathVariable int y,@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,@RequestParam UUID runId,Authentication auth) {
        source(projectId,aoiVersionId,runId,auth);TileController.coordinates(z,x,y);
        if(!Set.of("count","density").contains(kind))throw new DomainError(404,"Population layer unavailable");
        if(!requests.tryAcquire())throw new DomainError(429,"Population tile capacity busy; retry");
        try {
            var request=java.net.http.HttpRequest.newBuilder(URI.create(tileUrl+"/population/"+kind+"/"+z+"/"+x+"/"+y+".png?projectId="+projectId+"&runId="+runId)).timeout(Duration.ofSeconds(20)).header("X-Therma-Service-Token",token).GET().build();
            var response=http.send(request,HttpResponse.BodyHandlers.ofInputStream());byte[] raw;try(var in=response.body()){raw=in.readNBytes(2097153);}
            if(response.statusCode()!=200 || raw.length>2097152)throw new DomainError(503,"Population tile unavailable; use geographic summary");
            return ResponseEntity.ok().header("Vary","Authorization").header("X-Therma-Use","LOCAL_RESEARCH_ONLY; REDISTRIBUTION_DISABLED").contentType(MediaType.IMAGE_PNG).body(raw);
        }catch(DomainError e){throw e;}catch(InterruptedException e){Thread.currentThread().interrupt();throw new DomainError(503,"Population tile interrupted");}catch(Exception e){throw new DomainError(503,"Population tile unavailable");}finally{requests.release();}
    }
    @PostMapping("/api/v1/population/exports")
    JsonNode export(@RequestBody Query q,Authentication auth) {
        source(q.projectId(),q.aoiVersionId(),q.populationRunId(),auth);throw new DomainError(409,product().path("restrictionReason").asText());
    }
    @GetMapping("/api/v1/population/exports/metadata")
    JsonNode metadata(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,@RequestParam UUID runId,@RequestParam(required=false) UUID thermalRunId,Authentication auth) {
        var s=source(projectId,aoiVersionId,runId,auth);var content=new ObjectMapper().createObjectNode();
        content.set("sourceProduct",product());content.set("coverageAndResolution",s.manifest().path("result").path("summary"));
        if(thermalRunId!=null) {var thermal=evidence.source(projectId,aoiVersionId,thermalRunId,"COG_PREPARE");content.set("selectedThermalObservation",thermal.manifest().path("result").path("summary"));content.put("thermalManifestSha256",thermal.manifestSha256());}
        content.put("runId",runId.toString()).put("manifestSha256",s.manifestSha256()).put("exportClass","RESEARCH_ONLY").put("exportScope","METADATA_ONLY; population rasters and derived values excluded").put("independentValidation","NOT_PERFORMED");
        content.put("aggregationMethod","Uniform within full native footprints; population_count_allocation1.1.0; EPSG6933 equal-area intersection areas; no count resampling/extrapolation");
        content.put("geographicSupport","Exact authorized AOI; selection results are local only");content.put("limitations","2020 modelled residential estimates; independent LST dates; no actual occupancy, personal exposure, air-temperature exposure or health risk; research only; redistribution applicability unresolved");
        var result=ReportDocument.envelope(new ObjectMapper(),content);result.put("exportId",UUID.randomUUID().toString());result.set("product",new ObjectMapper().valueToTree(AnalyticalProductPolicy.derive(List.of(s))));return result;
    }
}

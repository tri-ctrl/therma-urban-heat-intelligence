package org.therma;

import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.*;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

/** Sequential local research adapter over retained facilities and population calculations. */
@RestController
class FacilityComparisonController {
    record Query(UUID projectId, UUID aoiVersionId, UUID catalogueRunId, List<UUID> facilityIds,
        UUID thermalRunId, UUID opticalRunId, UUID populationRunId, int bufferMeters, String purpose) {}
    private final JdbcTemplate db;
    private final StudyController study;
    private final PublishedEvidence evidence;
    private final PopulationController population;
    private final JobController jobs;
    private final VegetationAnalysis vegetation;
    private final ObjectMapper mapper=new ObjectMapper();
    private final java.util.concurrent.Semaphore requests=new java.util.concurrent.Semaphore(2,true);
    FacilityComparisonController(JdbcTemplate db, StudyController study, PublishedEvidence evidence, PopulationController population, JobController jobs, VegetationAnalysis vegetation) {
        this.db=db;this.study=study;this.evidence=evidence;this.population=population;this.jobs=jobs;this.vegetation=vegetation;
    }
    static void validate(Query q) {
        if(q==null || q.projectId()==null || q.aoiVersionId()==null || q.catalogueRunId()==null || q.facilityIds()==null || q.facilityIds().isEmpty() || q.facilityIds().size()>5 || q.facilityIds().stream().anyMatch(Objects::isNull) || new HashSet<>(q.facilityIds()).size()!=q.facilityIds().size())
            throw new DomainError(422,"Exact study/catalogue and one to five distinct stable facility IDs required");
        if(!Set.of(100,300,500).contains(q.bufferMeters())) throw new DomainError(422,"Shared facility buffer must be100/300/500metres");
        PopulationController.localPurpose(q.purpose());
    }
    private ObjectNode missing(String reason) {
        var n=mapper.createObjectNode();n.put("status","UNAVAILABLE").put("nullReason",reason);
        for(String key:List.of("mean","minimum","maximum","validAreaM2","validCoverageFraction")) n.putNull(key);
        return n;
    }
    ObjectNode statistics(Query q, UUID run, String geometry, double area, String unit) {
        var result=missing(run==null?"MISSING_SOURCE":"OUTSIDE_AUTHORIZED_AOI");result.put("unit",unit);
        if(run==null || area<=0) return result;
        var values=db.queryForMap("WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom), c AS (SELECT value,ST_Area(ST_Intersection(ST_Transform(t.geom,6933),g.geom)) area FROM therma.tile_cell t CROSS JOIN g WHERE t.project_id=? AND t.run_id=? AND ST_Intersects(ST_Transform(t.geom,6933),g.geom)) SELECT sum(value*area)/NULLIF(sum(area) FILTER(WHERE value IS NOT NULL),0) mean,min(value) FILTER(WHERE area>0) minimum,max(value) FILTER(WHERE area>0) maximum,COALESCE(sum(area) FILTER(WHERE value IS NOT NULL),0) valid FROM c",geometry,q.projectId(),run);
        double valid=((Number)values.get("valid")).doubleValue();double coverage=Math.min(1,valid/area);
        for(String key:List.of("mean","minimum","maximum")) result.set(key,mapper.valueToTree(values.get(key)));
        result.put("validAreaM2",valid).put("validCoverageFraction",coverage).put("status",valid<=0?"UNAVAILABLE":coverage<1-1e-9?"PARTIAL":"AVAILABLE");
        if(valid<=0) result.put("nullReason","NO_VALID_PUBLISHED_CELL_SUPPORT");else result.putNull("nullReason");
        return result;
    }
    private JsonNode source(Query q, UUID run, String algorithm, Map<String,Object> sources, String key) {
        if(run==null) {sources.put(key,Map.of("status","UNAVAILABLE","nullReason","MISSING_SOURCE"));return mapper.nullNode();}
        var s=evidence.source(q.projectId(),q.aoiVersionId(),run,algorithm);
        var node=mapper.createObjectNode();node.put("runId",run.toString()).put("manifestSha256",s.manifestSha256());
        node.set("summary",s.manifest().path("result").path("summary"));node.set("algorithm",s.manifest().path("algorithm"));
        sources.put(key,node);return node;
    }
    @PostMapping("/api/v1/facilities/comparisons")
    Map<String,Object> compare(@RequestBody Query q, Authentication auth) {
        validate(q);study.scope(q.projectId(),q.aoiVersionId(),auth);
        var sources=new LinkedHashMap<String,Object>();
        source(q,q.catalogueRunId(),"URBAN_OBJECTS",sources,"facilities");
        source(q,q.thermalRunId(),"COG_PREPARE",sources,"lst");source(q,q.opticalRunId(),"VEGETATION",sources,"ndvi");
        if(q.populationRunId()!=null) source(q,q.populationRunId(),"POPULATION",sources,"population");
        else sources.put("population",Map.of("status","UNAVAILABLE","nullReason","MISSING_SOURCE"));
        // Preflight all identities before doing any analysis; never return a mixed-scope partial batch.
        var facilities=new ArrayList<Map<String,Object>>();
        for(UUID id:q.facilityIds()) {
            var rows=db.queryForList("SELECT id::text,source_id,categories::text,tags::text,source_sha256,source_updated_at,timestamp_null_reason,ST_AsGeoJSON(geom,15) geometry,ST_AsGeoJSON(ST_PointOnSurface(geom),15) marker FROM therma.urban_object WHERE project_id=? AND run_id=? AND id=?",q.projectId(),q.catalogueRunId(),id);
            if(rows.size()!=1) throw new DomainError(404,"Selected facility unavailable in exact authorized catalogue");
            var f=rows.getFirst();for(String key:List.of("categories","tags","geometry","marker")) f.put(key,jobs.parse((String)f.get(key)));
            if(f.get("source_updated_at") instanceof java.sql.Timestamp timestamp) f.put("source_updated_at",timestamp.toInstant().toString());
            f.put("name",((JsonNode)f.get("tags")).path("name").isTextual()?((JsonNode)f.get("tags")).path("name").asText():null);
            f.put("nameNullReason",f.get("name")==null?"SOURCE_NAME_MISSING":null);f.put("catalogueRunId",q.catalogueRunId());facilities.add(f);
        }
        if(!requests.tryAcquire()) throw new DomainError(429,"Facility comparison capacity busy; retry");
        try {
            var items=new ArrayList<ObjectNode>();var requestedGeometries=new ArrayList<String>();var supportedGeometries=new ArrayList<String>();
            for(var f:facilities) {
                String region="WITH r AS (SELECT ST_Transform(ST_Buffer(ST_Transform(o.geom,32640),?),6933) requested,ST_Transform(a.geom,6933) aoi FROM therma.urban_object o JOIN control.aoi_version a ON a.id=? AND a.project_id=o.project_id WHERE o.project_id=? AND o.run_id=? AND o.id=?::uuid), g AS (SELECT requested,ST_Intersection(requested,aoi) supported FROM r) ";
                var geometry=db.queryForMap(region+"SELECT ST_Area(requested) requested_area,ST_Area(supported) supported_area,ST_AsGeoJSON(requested,15) requested_metric,ST_AsGeoJSON(supported,15) supported_metric,ST_AsGeoJSON(ST_Transform(requested,4326),15) requested,ST_AsGeoJSON(ST_Transform(supported,4326),15) supported FROM g",q.bufferMeters(),q.aoiVersionId(),q.projectId(),q.catalogueRunId(),f.get("id"));
                double requested=((Number)geometry.get("requested_area")).doubleValue(),supported=((Number)geometry.get("supported_area")).doubleValue();
                if(requested<=0 || requested>25000000) throw new DomainError(422,"Facility context exceeds existing25km² analysis bound");
                requestedGeometries.add((String)geometry.get("requested_metric"));supportedGeometries.add((String)geometry.get("supported_metric"));
                var item=mapper.createObjectNode();item.set("facility",mapper.valueToTree(f));item.put("bufferMeters",q.bufferMeters()).put("requestedAreaM2",requested).put("supportedAreaM2",supported).put("aoiCoverageFraction",supported/requested);
                item.put("status",supported<=0?"UNAVAILABLE":supported/requested<1-1e-9?"PARTIAL":"AVAILABLE");
                if(supported<=0) item.put("nullReason","OUTSIDE_AUTHORIZED_AOI");else if(supported/requested<1-1e-9) item.put("nullReason","PARTIAL_AUTHORIZED_AOI_SUPPORT");else item.putNull("nullReason");
                item.set("requestedGeometry",jobs.parse((String)geometry.get("requested")));item.set("supportedGeometry",supported<=0?mapper.nullNode():jobs.parse((String)geometry.get("supported")));
                item.set("lst",statistics(q,q.thermalRunId(),(String)geometry.get("supported_metric"),supported,"degree_Celsius"));
                item.set("ndvi",statistics(q,q.opticalRunId(),(String)geometry.get("supported_metric"),supported,"unitless"));
                var mappedVegetation=vegetation.mapped(q.projectId(),q.catalogueRunId(),(String)geometry.get("supported_metric"),supported);mappedVegetation.remove("union_metric");
                item.set("vegetation",mapper.valueToTree(mappedVegetation));
                item.set("historicalLandCover",mapper.valueToTree(vegetation.historical(q.projectId(),q.opticalRunId(),(String)geometry.get("supported_metric"),supported)));
                if(q.populationRunId()==null) item.set("population",missing("MISSING_SOURCE"));
                else {
                    var pop=(ObjectNode)population.summary(new PopulationController.Query(q.projectId(),q.aoiVersionId(),q.populationRunId(),null,q.thermalRunId(),null,null,q.catalogueRunId(),(String)f.get("id"),q.bufferMeters(),"RESEARCH"),auth);
                    if(pop.path("thermalOverlap") instanceof ObjectNode joint) joint.remove("distribution");
                    pop.remove(List.of("geographicSupport","facility","thermalSource"));
                    pop.put("status",pop.path("estimatedPopulationOnValidSupport").isNumber()?pop.path("validCoverageFraction").asDouble()<1-1e-9 || supported/requested<1-1e-9?"PARTIAL":"AVAILABLE":"UNAVAILABLE");
                    item.set("population",pop);
                }
                items.add(item);
            }
            var overlaps=new ArrayList<Map<String,Object>>();
            for(int i=0;i<items.size();i++) for(int j=i+1;j<items.size();j++) {
                var a=db.queryForMap("SELECT ST_Area(ST_Intersection(ST_SetSRID(ST_GeomFromGeoJSON(?),6933),ST_SetSRID(ST_GeomFromGeoJSON(?),6933))) requested,ST_Area(ST_Intersection(ST_SetSRID(ST_GeomFromGeoJSON(?),6933),ST_SetSRID(ST_GeomFromGeoJSON(?),6933))) supported",requestedGeometries.get(i),requestedGeometries.get(j),supportedGeometries.get(i),supportedGeometries.get(j));
                if(((Number)a.get("requested")).doubleValue()>1e-6) overlaps.add(Map.of("firstId",q.facilityIds().get(i),"secondId",q.facilityIds().get(j),"requestedOverlapAreaM2",a.get("requested"),"supportedOverlapAreaM2",a.get("supported")));
            }
            var result=new LinkedHashMap<String,Object>();result.put("items",items);result.put("overlaps",overlaps);result.put("parameters",q);result.put("sources",sources);
            result.put("dataMode","REAL");result.put("classification","DESCRIPTIVE_LOCAL_RESEARCH");result.put("algorithm",Map.of("id","FACILITY_COMPARISON","version","1.0.0"));
            result.put("areaCrs","EPSG:6933");result.put("bufferCrs","EPSG:32640");result.put("exportAllowed",false);result.put("reviewStatus","PENDING");result.put("independentValidation","NOT_PERFORMED");result.put("comparabilityStatus","DRAFT");
            result.put("limitations",List.of("Identical requested buffers are clipped to the unchanged authorized AOI; values use differing valid support where coverage differs. Compare coverage before interpreting descriptive differences.","LST/NDVI coverage uses accepted published cell footprints; within-cell QA and native resolution remain in source evidence. No subcell valid location is inferred.","WorldPop2020 residential estimates, individual LST acquisition, optical acquisition and facility source dates are independent; NDVI is not measured canopy cover.","LST is surface temperature, not air temperature, UTCI or personal heat exposure. Residential estimates are not facility users or occupancy.","Overlapping buffers are not independent; do not sum their population values. No extrapolation, composite score, vulnerability or intervention ranking.","Software checks are not scientific validation. TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT.","© OpenStreetMap contributors / ODbL; retained inventory completeness and missing names/attributes remain unknown.",PopulationController.product().path("restrictionReason").asText()));
            return result;
        } finally {requests.release();}
    }
}

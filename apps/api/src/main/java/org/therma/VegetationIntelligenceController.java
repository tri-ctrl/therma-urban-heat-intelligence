package org.therma;

import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

/** Bounded descriptive vegetation profiles; no canopy, change or cooling model. */
@RestController
class VegetationIntelligenceController {
    record Thresholds(Double maximumMappedRatio,Double maximumNdvi,Double minimumLstC,Double minimumPopulation) {}
    record Query(UUID projectId,UUID aoiVersionId,UUID catalogueRunId,JsonNode geometry,UUID objectId,
        UUID hotspotRunId,String componentId,int bufferMeters,UUID thermalRunId,UUID opticalRunId,
        UUID populationRunId,String purpose,Thresholds screening) {}
    private final JdbcTemplate db;private final StudyController study;private final PublishedEvidence evidence;
    private final JobController jobs;private final VegetationAnalysis analysis;private final FacilityComparisonController context;private final PopulationController population;
    private final ObjectMapper mapper=new ObjectMapper();private final java.util.concurrent.Semaphore requests=new java.util.concurrent.Semaphore(2,true);
    VegetationIntelligenceController(JdbcTemplate db,StudyController study,PublishedEvidence evidence,JobController jobs,VegetationAnalysis analysis,FacilityComparisonController context,PopulationController population) {
        this.db=db;this.study=study;this.evidence=evidence;this.jobs=jobs;this.analysis=analysis;this.context=context;this.population=population;
    }
    static void validate(Query q) {
        if(q==null) throw new DomainError(422,"Exact study required");
        BuildingMorphologyController.validate(new BuildingMorphologyController.Query(q.projectId(),q.aoiVersionId(),q.catalogueRunId(),q.geometry(),q.objectId(),q.hotspotRunId(),q.componentId(),q.bufferMeters(),q.thermalRunId(),q.opticalRunId(),q.populationRunId(),q.purpose()));
        var t=q.screening();if(t==null)return;
        range(t.maximumMappedRatio(),0,1);range(t.maximumNdvi(),-1,1);range(t.minimumLstC(),-100,100);range(t.minimumPopulation(),0,100000000);
        if(t.maximumMappedRatio()==null && t.maximumNdvi()==null && t.minimumLstC()==null && t.minimumPopulation()==null) throw new DomainError(422,"Choose at least one visible screening threshold");
    }
    private static void range(Double value,double low,double high) {if(value!=null && (!Double.isFinite(value) || value<low || value>high))throw new DomainError(422,"Screening threshold outside supported range");}
    private void source(Query q,UUID run,String algorithm,String key,Map<String,Object> sources) {
        if(run==null) {sources.put(key,Map.of("status","UNAVAILABLE","nullReason","MISSING_SOURCE"));return;}
        var s=evidence.source(q.projectId(),q.aoiVersionId(),run,algorithm);
        var node=mapper.createObjectNode();node.put("runId",run.toString()).put("manifestSha256",s.manifestSha256());node.set("summary",s.manifest().path("result").path("summary"));node.set("algorithm",s.manifest().path("algorithm"));
        // Source registry metadata is retained without storage keys, signed URLs or credentials.
        var provenance=node.putArray("provenance");
        for(var a:s.manifest().path("result").path("assets")) {var m=a.path("metadata");if(m.has("license")) {var n=provenance.addObject();n.put("asset",a.path("asset").asText());n.set("sha256",a.path("sha256"));for(String k:List.of("license","attribution","acquiredAt","sourceVintage","sourceUrl"))if(m.has(k))n.set(k,m.path(k));}}
        sources.put(key,node);
    }
    @PostMapping("/api/v1/gis/vegetation")
    Map<String,Object> summary(@RequestBody Query q,Authentication auth) {
        validate(q);study.scope(q.projectId(),q.aoiVersionId(),auth);
        var sources=new LinkedHashMap<String,Object>();source(q,q.catalogueRunId(),"URBAN_OBJECTS","inventory",sources);source(q,q.thermalRunId(),"COG_PREPARE","lst",sources);source(q,q.opticalRunId(),"VEGETATION","ndvi",sources);source(q,q.populationRunId(),"POPULATION","population",sources);
        if(!requests.tryAcquire())throw new DomainError(429,"Vegetation analysis capacity busy; retry");
        try {
            String requested=db.queryForObject("SELECT ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM control.aoi_version WHERE id=? AND project_id=?",String.class,q.aoiVersionId(),q.projectId());
            if(q.geometry()!=null) requested=db.queryForObject("SELECT ST_AsGeoJSON(ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(?),4326),6933),15)",String.class,q.geometry().toString());
            if(q.objectId()!=null) {
                var rows=db.queryForList("SELECT ST_AsGeoJSON(ST_Transform(CASE WHEN ?>0 THEN ST_Buffer(ST_Transform(geom,32640),?) ELSE ST_Transform(geom,32640) END,6933),15) geometry FROM therma.urban_object WHERE project_id=? AND run_id=? AND id=?",q.bufferMeters(),q.bufferMeters(),q.projectId(),q.catalogueRunId(),q.objectId());
                if(rows.size()!=1) throw new DomainError(404,"Selected context object unavailable in exact catalogue");requested=(String)rows.getFirst().get("geometry");
            }
            if(q.componentId()!=null) {
                source(q,q.hotspotRunId(),"HOTSPOT_PERSISTENCE","context",sources);
                var rows=db.queryForList(SpatialContextController.REGION+"SELECT ST_AsGeoJSON(ST_Transform(geom,6933),15) geometry FROM clipped_region",q.bufferMeters(),q.bufferMeters(),q.aoiVersionId(),q.projectId(),q.hotspotRunId(),q.componentId());
                if(rows.size()!=1) throw new DomainError(404,"Selected published geographic context unavailable");requested=(String)rows.getFirst().get("geometry");
            }
            String region="WITH r AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom,ST_Transform(a.geom,6933) aoi FROM control.aoi_version a WHERE a.id=? AND a.project_id=?) ";
            var support=db.queryForMap(region+"SELECT ST_IsValid(geom) valid,ST_Area(geom) requested_area,ST_CoveredBy(ST_Transform(geom,32640),ST_Buffer(ST_Transform(aoi,32640),5000)) nearby,ST_Area(ST_Intersection(geom,aoi)) supported_area,ST_AsGeoJSON(ST_Intersection(geom,aoi),15) metric,ST_AsGeoJSON(ST_Transform(geom,4326),15) requested,ST_AsGeoJSON(ST_Transform(ST_Intersection(geom,aoi),4326),15) supported FROM r",requested,q.aoiVersionId(),q.projectId());
            double requestedArea=((Number)support.get("requested_area")).doubleValue(),area=((Number)support.get("supported_area")).doubleValue();
            if(!Boolean.TRUE.equals(support.get("valid")) || !Boolean.TRUE.equals(support.get("nearby")) || requestedArea<=0 || requestedArea>25000000) throw new DomainError(422,"Valid positive-area support required, at most25km² within5km of AOI; buffer point/line objects");
            String metric=(String)support.get("metric");
            var mapped=analysis.mapped(q.projectId(),q.catalogueRunId(),metric,area);String union=(String)mapped.remove("union_metric");
            double vegetationArea=mapped.get("mappedVegetationAreaM2") instanceof Number n?n.doubleValue():0;
            var adapter=new FacilityComparisonController.Query(q.projectId(),q.aoiVersionId(),q.catalogueRunId(),List.of(),q.thermalRunId(),q.opticalRunId(),null,0,"RESEARCH");
            var result=new LinkedHashMap<String,Object>();result.put("mapped",mapped);result.put("historicalLandCover",analysis.historical(q.projectId(),q.opticalRunId(),metric,area));
            result.put("lst",context.statistics(adapter,q.thermalRunId(),metric,area,"degree_Celsius"));result.put("ndvi",context.statistics(adapter,q.opticalRunId(),metric,area,"unitless"));
            for(var pair:List.of(new AbstractMap.SimpleEntry<>("lstOnMappedVegetation",q.thermalRunId()),new AbstractMap.SimpleEntry<>("ndviOnMappedVegetation",q.opticalRunId()))) {
                var stats=context.statistics(adapter,pair.getValue(),union==null?metric:union,vegetationArea,pair.getKey().startsWith("lst")?"degree_Celsius":"unitless");
                if(pair.getValue()!=null && area>0 && vegetationArea==0)stats.put("nullReason","NO_MAPPED_VEGETATION_SUPPORT");result.put(pair.getKey(),stats);
            }
            result.put("jointContext",joint(q,metric,area,union));
            JsonNode pop=null;String popReason=q.populationRunId()==null?"MISSING_SOURCE":q.componentId()!=null?"PERSISTENCE_POPULATION_CONTEXT_RESTRICTED":area<=0?"OUTSIDE_AUTHORIZED_AOI":null;
            if(popReason==null) pop=population.summary(new PopulationController.Query(q.projectId(),q.aoiVersionId(),q.populationRunId(),q.geometry(),q.thermalRunId(),null,null,q.objectId()==null?null:q.catalogueRunId(),q.objectId()==null?null:q.objectId().toString(),q.bufferMeters(),"RESEARCH"),auth);
            result.put("screening",screen(q,metric,area,union,pop));
            if(pop instanceof ObjectNode p) {if(p.path("thermalOverlap") instanceof ObjectNode t)t.remove("distribution");p.remove(List.of("geographicSupport","facility","thermalSource"));}
            result.put("populationContext",pop);result.put("populationContextNullReason",popReason);
            result.put("vegetationLayer",objects(q,metric,true));result.put("parkLayer",objects(q,metric,false));
            result.put("requestedGeometry",jobs.parse((String)support.get("requested")));result.put("supportedGeometry",area>0?jobs.parse((String)support.get("supported")):null);
            result.put("requestedAreaM2",requestedArea);result.put("supportedAreaM2",area);result.put("aoiCoverageFraction",area/requestedArea);result.put("status",area<=0?"UNAVAILABLE":area<requestedArea*(1-1e-9)?"PARTIAL":"AVAILABLE");result.put("nullReason",area<=0?"OUTSIDE_AUTHORIZED_AOI":null);
            result.put("parameters",q);result.put("sources",sources);result.put("algorithm",Map.of("id","VEGETATION_PROFILE","version",VegetationAnalysis.VERSION));result.put("areaCrs","EPSG:6933");result.put("bufferCrs","EPSG:32640");result.put("classification","DESCRIPTIVE_LOCAL_RESEARCH");result.put("dataMode","REAL");result.put("exportAllowed",false);result.put("reviewStatus","PENDING");result.put("independentValidation","NOT_PERFORMED");result.put("comparabilityStatus","DRAFT");result.put("limitations",LIMITATIONS);return result;
        } finally {requests.release();}
    }
    private Map<String,Object> objects(Query q,String metric,boolean vegetation) {
        var rows=db.queryForList("WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom) SELECT id::text,source_id,tags->>'name' name,COALESCE(tags->>'natural',tags->>'landuse',tags->>'leisure') tag,ST_AsGeoJSON(ST_Transform(ST_Intersection(ST_Transform(o.geom,6933),g.geom),4326),9) geometry FROM "+VegetationAnalysis.FROM+" CROSS JOIN g WHERE project_id=? AND run_id=? AND "+(vegetation?"vegetation AND ST_Dimension(o.geom)=2":"park")+" AND ST_Intersects(o.geom,ST_Transform(g.geom,4326)) ORDER BY id LIMIT 2001",metric,q.projectId(),q.catalogueRunId());
        if(rows.size()>2000)throw new DomainError(422,"Vegetation display exceeds 2000 objects; narrow selection");
        var features=new ArrayList<Map<String,Object>>();for(var row:rows) {var geometry=jobs.parse((String)row.remove("geometry"));row.put("runId",q.catalogueRunId());features.add(Map.of("type","Feature","geometry",geometry,"properties",row));}return Map.of("type","FeatureCollection","features",features);
    }
    private Map<String,Object> joint(Query q,String metric,double area,String union) {
        var r=new LinkedHashMap<String,Object>();for(String k:List.of("validAreaM2","validCoverageFraction","meanLstC","meanNdvi","mappedVegetationAreaM2"))r.put(k,null);
        r.put("status","UNAVAILABLE");r.put("nullReason",area<=0?"OUTSIDE_AUTHORIZED_AOI":q.thermalRunId()==null || q.opticalRunId()==null?"MISSING_LST_OR_NDVI_SOURCE":"NO_JOINT_ACCEPTED_CELL_SUPPORT");
        if(area<=0 || q.thermalRunId()==null || q.opticalRunId()==null)return r;
        var v=db.queryForMap("WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom),c AS (SELECT t.value lst,n.value ndvi,ST_Intersection(ST_Intersection(ST_Transform(t.geom,6933),ST_Transform(n.geom,6933)),g.geom) geom FROM therma.tile_cell t JOIN therma.tile_cell n ON n.project_id=t.project_id AND n.cell_id=t.cell_id CROSS JOIN g WHERE t.project_id=? AND t.run_id=? AND n.run_id=? AND t.value IS NOT NULL AND n.value IS NOT NULL AND ST_Intersects(t.geom,ST_Transform(g.geom,32640))) SELECT COALESCE(sum(ST_Area(geom)),0) valid,sum(lst*ST_Area(geom))/NULLIF(sum(ST_Area(geom)),0) lst,sum(ndvi*ST_Area(geom))/NULLIF(sum(ST_Area(geom)),0) ndvi,COALESCE(sum(ST_Area(ST_Intersection(geom,ST_SetSRID(ST_GeomFromGeoJSON(?),6933)))),0) vegetation FROM c",metric,q.projectId(),q.thermalRunId(),q.opticalRunId(),union);
        double valid=((Number)v.get("valid")).doubleValue();r.put("validAreaM2",valid);r.put("validCoverageFraction",Math.min(1,valid/area));r.put("meanLstC",v.get("lst"));r.put("meanNdvi",v.get("ndvi"));r.put("mappedVegetationAreaM2",valid>0?v.get("vegetation"):null);r.put("status",valid<=0?"UNAVAILABLE":valid/area<1-1e-9?"PARTIAL":"AVAILABLE");r.put("nullReason",valid>0?null:"NO_JOINT_ACCEPTED_CELL_SUPPORT");return r;
    }
    private Map<String,Object> screen(Query q,String metric,double area,String union,JsonNode population) {
        var r=new LinkedHashMap<String,Object>();r.put("thresholds",q.screening());r.put("candidateCount",0);r.put("unknownCount",0);r.put("evaluatedCount",0);r.put("features",Map.of("type","FeatureCollection","features",List.of()));r.put("status","UNAVAILABLE");r.put("nullReason",q.screening()==null?"SCREENING_NOT_REQUESTED":area<=0?"OUTSIDE_AUTHORIZED_AOI":"MISSING_ANALYSIS_GRID_SOURCE");
        UUID grid=q.thermalRunId()!=null?q.thermalRunId():q.opticalRunId();if(q.screening()==null || area<=0 || grid==null)return r;
        var cells=db.queryForList("WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom),c AS (SELECT t.cell_id,ST_Intersection(ST_Transform(t.geom,6933),g.geom) geom FROM therma.tile_cell t CROSS JOIN g WHERE t.project_id=? AND t.run_id=? AND ST_Intersects(t.geom,ST_Transform(g.geom,32640))) SELECT cell_id,ST_AsGeoJSON(geom,15) metric,ST_AsGeoJSON(ST_Transform(geom,4326),9) geometry,ST_Area(geom) area,COALESCE(ST_Area(ST_Intersection(geom,ST_SetSRID(ST_GeomFromGeoJSON(?),6933)))/ST_Area(geom),0) mapped FROM c WHERE ST_Area(geom)>0 ORDER BY cell_id LIMIT 2501",metric,q.projectId(),grid,union);
        if(cells.size()>2500)throw new DomainError(422,"Screening exceeds 2500 cells; narrow support");
        var lst=values(q.projectId(),q.thermalRunId());var ndvi=values(q.projectId(),q.opticalRunId());var pops=new HashMap<String,JsonNode>();
        if(population!=null)for(var p:population.path("thermalOverlap").path("distribution"))pops.put(p.path("thermalCellId").asText(),p);
        var features=new ArrayList<Map<String,Object>>();int unknown=0,evaluated=0;var t=q.screening();
        for(var c:cells) {
            String id=(String)c.get("cell_id");double a=((Number)c.get("area")).doubleValue();
            double mapped=((Number)c.get("mapped")).doubleValue();
            Double l=lst.get(id),n=ndvi.get(id);JsonNode p=pops.get(id);Double persons=p==null?null:p.path("estimatedPopulationOnJointSupport").asDouble();
            boolean missing=t.maximumNdvi()!=null && n==null || t.minimumLstC()!=null && l==null || t.minimumPopulation()!=null && persons==null;
            if(missing){unknown++;continue;}evaluated++;
            if(t.maximumMappedRatio()!=null && mapped>t.maximumMappedRatio() || t.maximumNdvi()!=null && n>t.maximumNdvi() || t.minimumLstC()!=null && l<t.minimumLstC() || t.minimumPopulation()!=null && persons<t.minimumPopulation())continue;
            var props=new LinkedHashMap<String,Object>();props.put("id",id);props.put("runId",grid);props.put("kind",q.thermalRunId()!=null?"thermal":"optical");props.put("mappedVegetationRatio",mapped);props.put("ndvi",n);props.put("lstC",l);props.put("estimatedResidentialPopulation",persons);props.put("populationValidAreaM2",p==null?null:p.path("jointValidAreaM2").asDouble());props.put("supportedAreaM2",a);props.put("classification","SCREENING_CANDIDATE; not approved planting location");features.add(Map.of("type","Feature","geometry",jobs.parse((String)c.get("geometry")),"properties",props));
        }
        r.put("candidateCount",features.size());r.put("unknownCount",unknown);r.put("evaluatedCount",evaluated);r.put("features",Map.of("type","FeatureCollection","features",features));r.put("status",evaluated==0?"UNAVAILABLE":unknown>0?"PARTIAL":"AVAILABLE");r.put("nullReason",evaluated==0?"NO_CELLS_WITH_ALL_REQUESTED_INDICATORS":null);return r;
    }
    private Map<String,Double> values(UUID project,UUID run) {
        var r=new HashMap<String,Double>();if(run==null)return r;
        var rows=db.queryForList("SELECT cell_id,value FROM therma.tile_cell WHERE project_id=? AND run_id=? LIMIT 2501",project,run);
        if(rows.size()>2500)throw new DomainError(422,"Source exceeds 2500 cells");
        for(var c:rows)if(c.get("value") instanceof Number v)r.put((String)c.get("cell_id"),v.doubleValue());return r;
    }
    static final List<String> LIMITATIONS=List.of(
        "Mapped vegetation means explicit natural wood/scrub/grassland/heath or landuse forest/grass/meadow/orchard/vineyard/plant_nursery polygons. Parks/gardens/recreation grounds are separate context; paved surfaces may occur. Neither is verified canopy.",
        "OSM inventory completeness and positional accuracy are UNKNOWN. Zero mapped area means zero retained tagged polygon area, not observed vegetation absence. Actual total vegetation, tree count, canopy extent and vegetation height remain null with reasons.",
        "All polygon areas use unioned EPSG6933 intersections with requested support and exact authorized AOI. Park area and tagged vegetation area can overlap; never add these or historical classes as independent coverage.",
        "NDVI is an OBSERVED spectral index, not canopy coverage, individual trees, vegetation health, shadow or cooling. Native optical10m/SCL20m; accepted100m summaries retain QA. LST is OBSERVED surface temperature, not air temperature or UTCI; native thermal100m.",
        "WorldCover2021 is MODELLED historical classification. Geographic class estimates apply published100m cell mixtures to clipped areas; no subcell class locations, contemporary vegetation or canopy are inferred. Bare/sparse class60 is excluded from vegetation classes.",
        "Thermal/NDVI overlap uses intersected accepted cell footprints. Native within-cell QA geography is unavailable; joint support is analytical accepted-cell coverage. Source acquisition dates, OSM snapshot, WorldCover2021 and WorldPop2020 are independent; no validated temporal change or causation.",
        "Screening applies explicit editable thresholds with AND logic to existing100m grid supports. Missing required indicators are UNKNOWN, excluded from candidates. Thresholds are descriptive user choices, not reviewed risk cutoffs; no composite score, heat risk, health vulnerability, cooling effect or planting suitability.",
        "Population uses existing uniform-native-footprint equal-area allocation on valid support; not facility occupancy. Do not sum overlapping facility buffers. Hotspot population inference remains restricted. WorldPop values/assets and derived analyses remain local only; source-specific export and redistribution guards are unchanged.",
        "© OpenStreetMap contributors / ODbL; contains modified Copernicus Sentinel data; ESA WorldCover2021 / CC BY4.0. Preserve source attribution and obligations. Engineering only: review PENDING; TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT; no scientific or external release approval.");
}

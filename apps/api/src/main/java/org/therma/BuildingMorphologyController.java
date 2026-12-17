package org.therma;

import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

/** Read-only local morphology over retained authorized building polygons. */
@RestController
class BuildingMorphologyController {
    record Query(UUID projectId,UUID aoiVersionId,UUID catalogueRunId,JsonNode geometry,
        UUID objectId,UUID hotspotRunId,String componentId,int bufferMeters,
        UUID thermalRunId,UUID opticalRunId,UUID populationRunId,String purpose) {}
    private final JdbcTemplate db;private final StudyController study;private final PublishedEvidence evidence;
    private final JobController jobs;private final FacilityComparisonController context;private final PopulationController population;
    private final ObjectMapper mapper=new ObjectMapper();
    private final java.util.concurrent.Semaphore requests=new java.util.concurrent.Semaphore(2,true);
    BuildingMorphologyController(JdbcTemplate db,StudyController study,PublishedEvidence evidence,JobController jobs,
        FacilityComparisonController context,PopulationController population) {
        this.db=db;this.study=study;this.evidence=evidence;this.jobs=jobs;this.context=context;this.population=population;
    }
    static void validate(Query q) {
        if(q==null || q.projectId()==null || q.aoiVersionId()==null || q.catalogueRunId()==null) throw new DomainError(422,"Exact study and building catalogue required");
        if(q.purpose()!=null && !q.purpose().equals("RESEARCH")) throw new DomainError(409,"Morphology is local RESEARCH only; release and export are not approved");
        if(!Set.of(0,100,300,500).contains(q.bufferMeters())) throw new DomainError(422,"Context buffer must be0/100/300/500metres");
        int supports=(q.geometry()!=null?1:0)+(q.objectId()!=null?1:0)+(q.componentId()!=null?1:0);
        if(supports>1) throw new DomainError(422,"Choose exactly one geographic support or the study AOI");
        if(q.geometry()!=null) {QueryGeometry.validate(q.geometry(),0);if(!q.geometry().path("type").asText().equals("Polygon")) throw new DomainError(422,"Morphology geographic selection requires a polygon");}
        if(q.componentId()!=null && (q.hotspotRunId()==null || q.componentId().isBlank() || q.componentId().length()>100)) throw new DomainError(422,"Exact published hotspot context required");
    }
    private void source(Query q,UUID run,String algorithm,String key,Map<String,Object> sources) {
        if(run==null) {sources.put(key,Map.of("status","UNAVAILABLE","nullReason","MISSING_SOURCE"));return;}
        var s=evidence.source(q.projectId(),q.aoiVersionId(),run,algorithm);
        sources.put(key,Map.of("runId",run,"manifestSha256",s.manifestSha256(),"summary",s.manifest().path("result").path("summary"),"algorithm",s.manifest().path("algorithm")));
    }
    @PostMapping("/api/v1/gis/morphology")
    Map<String,Object> summary(@RequestBody Query q,Authentication auth) {
        validate(q);study.scope(q.projectId(),q.aoiVersionId(),auth);
        var sources=new LinkedHashMap<String,Object>();source(q,q.catalogueRunId(),"URBAN_OBJECTS","buildings",sources);
        source(q,q.thermalRunId(),"COG_PREPARE","lst",sources);source(q,q.opticalRunId(),"VEGETATION","ndvi",sources);
        source(q,q.populationRunId(),"POPULATION","population",sources);
        if(!requests.tryAcquire()) throw new DomainError(429,"Morphology capacity busy; retry");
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
            String clipped="WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom), c AS (SELECT o.*,ST_Intersection(ST_Transform(o.geom,6933),g.geom) clipped FROM "+BuildingMorphology.from(true)+" CROSS JOIN g WHERE project_id=? AND run_id=? AND ST_Intersects(o.geom,ST_Transform(g.geom,4326))), b AS (SELECT * FROM c WHERE ST_Area(clipped)>0) ";
            var stats=db.queryForMap(clipped+"SELECT count(*) AS \"mappedBuildingCount\",count(height_m) AS \"knownHeightCount\",count(*) FILTER(WHERE height_m IS NULL) AS \"unknownHeightCount\",count(*) FILTER(WHERE extrudable) AS \"extrudableCount\",count(levels) AS \"levelsAvailableCount\",count(*) FILTER(WHERE NOT ST_CoveredBy(ST_Transform(geom,6933),(SELECT geom FROM g))) AS \"boundaryClippedCount\",COALESCE(sum(ST_Area(clipped)),0) AS \"summedFootprintAreaM2\",COALESCE(ST_Area(ST_UnaryUnion(ST_Collect(clipped))),0) AS \"footprintUnionAreaM2\",COALESCE(ST_Area(ST_UnaryUnion(ST_Collect(clipped) FILTER(WHERE height_m IS NOT NULL))),0) AS \"knownHeightUnionAreaM2\",min(height_m) AS \"heightMinimumM\",max(height_m) AS \"heightMaximumM\",avg(height_m) AS \"heightMeanM\",percentile_cont(0.5) WITHIN GROUP(ORDER BY height_m) AS \"heightMedianM\",ST_AsGeoJSON(ST_UnaryUnion(ST_Collect(clipped)),15) union_metric FROM b",metric,q.projectId(),q.catalogueRunId());
            long count=((Number)stats.get("mappedBuildingCount")).longValue();if(count>20000) throw new DomainError(422,"Morphology exceeds20000retained footprints; narrow the selection");
            double union=((Number)stats.get("footprintUnionAreaM2")).doubleValue();String unionMetric=(String)stats.remove("union_metric");
            stats.put("builtUpRatio",area>0?union/area:null);stats.put("buildingDensityPerKm2",area>0?count*1000000.0/area:null);
            stats.put("heightCountCoverageFraction",count>0?((Number)stats.get("knownHeightCount")).doubleValue()/count:null);
            stats.put("heightFootprintCoverageFraction",union>0?((Number)stats.get("knownHeightUnionAreaM2")).doubleValue()/union:null);
            stats.put("overlapRemovedAreaM2",((Number)stats.get("summedFootprintAreaM2")).doubleValue()-union);
            stats.put("totalBuildingCount",null);stats.put("inventoryCompleteness","UNKNOWN");stats.put("totalBuildingCountNullReason","INVENTORY_COMPLETENESS_UNKNOWN");
            stats.put("heightStatisticsNullReason",stats.get("heightMeanM")==null?"NO_SUPPORTED_SOURCE_HEIGHTS":null);
            if(area<=0) for(String key:List.of("mappedBuildingCount","footprintUnionAreaM2","summedFootprintAreaM2","knownHeightCount","unknownHeightCount","knownHeightUnionAreaM2","extrudableCount","levelsAvailableCount","boundaryClippedCount","overlapRemovedAreaM2")) stats.put(key,null);
            var result=new LinkedHashMap<String,Object>();result.put("statistics",stats);result.put("parameters",q);result.put("sources",sources);
            result.put("requestedAreaM2",requestedArea);result.put("supportedAreaM2",area);result.put("aoiCoverageFraction",area/requestedArea);
            result.put("requestedGeometry",jobs.parse((String)support.get("requested")));result.put("supportedGeometry",area>0?jobs.parse((String)support.get("supported")):null);
            result.put("status",area<=0?"UNAVAILABLE":area<requestedArea*(1-1e-9)?"PARTIAL":"AVAILABLE");result.put("nullReason",area<=0?"OUTSIDE_AUTHORIZED_AOI":count==0?"NO_MAPPED_FOOTPRINTS_IN_INCOMPLETE_INVENTORY":null);
            result.put("heightDistribution",db.queryForList(clipped+"SELECT CASE WHEN height_m IS NULL THEN 'UNKNOWN' WHEN height_m<25 THEN '0–25 m' WHEN height_m<100 THEN '25–100 m' WHEN height_m<200 THEN '100–200 m' ELSE '200–1000 m' END bin,count(*) count FROM b GROUP BY bin ORDER BY bin",metric,q.projectId(),q.catalogueRunId()));
            result.put("densityGrid",density(q,metric));
            var adapter=new FacilityComparisonController.Query(q.projectId(),q.aoiVersionId(),q.catalogueRunId(),List.of(),q.thermalRunId(),q.opticalRunId(),null,0,"RESEARCH");
            var thermal=new LinkedHashMap<String,Object>();
            for(var entry:List.of(new AbstractMap.SimpleEntry<>("lst",q.thermalRunId()),new AbstractMap.SimpleEntry<>("ndvi",q.opticalRunId()))) {
                var comparisons=new LinkedHashMap<String,Object>();String unit=entry.getKey().equals("lst")?"degree_Celsius":"unitless";
                comparisons.put("region",context.statistics(adapter,entry.getValue(),metric,area,unit));
                var footprintContext=context.statistics(adapter,entry.getValue(),unionMetric==null?metric:unionMetric,union,unit);
                if(entry.getValue()!=null && area>0 && union<=0) footprintContext.put("nullReason","NO_MAPPED_FOOTPRINT_SUPPORT");
                comparisons.put("mappedFootprints",footprintContext);thermal.put(entry.getKey(),comparisons);
            }
            result.put("descriptiveContext",thermal);
            if(q.populationRunId()!=null && area>0 && q.componentId()==null) {
                var pop=(ObjectNode)population.summary(new PopulationController.Query(q.projectId(),q.aoiVersionId(),q.populationRunId(),q.geometry(),null,null,null,q.objectId()==null?null:q.catalogueRunId(),q.objectId()==null?null:q.objectId().toString(),q.bufferMeters(),"RESEARCH"),auth);
                pop.remove(List.of("geographicSupport","facility","thermalSource"));result.put("populationContext",pop);
            } else {result.put("populationContext",null);result.put("populationContextNullReason",q.populationRunId()==null?"MISSING_SOURCE":q.componentId()!=null?"PERSISTENCE_POPULATION_CONTEXT_RESTRICTED":"OUTSIDE_AUTHORIZED_AOI");}
            result.put("algorithm",Map.of("id","BUILDING_MORPHOLOGY","version",BuildingMorphology.VERSION));result.put("areaCrs","EPSG:6933");result.put("bufferCrs","EPSG:32640");result.put("dataMode","REAL");result.put("classification","DESCRIPTIVE_LOCAL_RESEARCH");result.put("exportAllowed",false);result.put("reviewStatus","PENDING");result.put("independentValidation","NOT_PERFORMED");result.put("comparabilityStatus","DRAFT");
            result.put("limitations",List.of("Mapped polygon records only; inventory completeness UNKNOWN. Zero mapped records is not evidence of no buildings. Point records are excluded; uses and physical building identity are not independently verified.","Footprints are clipped to requested support and unchanged authorized AOI. Area and ratio use their union; overlapping polygons never add coverage twice. Count is distinct source records, including crossing footprints with positive intersection.","Height is source-reported metres above local ground; measurement method, accuracy, terrain and geodetic vertical reference UNKNOWN. Levels are not converted. Elevated-base buildings without explicit base height remain footprints in3D.","Height statistics describe only supported source heights, unweighted by area. Known-height union coverage can overlap unknown-height footprints; it does not establish complete3Dgeometry.","Density bins use250m EPSG6933 equal-area cells clipped to support. Count all positive-area footprint intersections per bin; crossing records occur in multiple bins. Bin counts are not additive. These are display summaries, not native inventory resolution.","LST/NDVI use accepted published cell footprints; valid coverage is relative to each analytical support. Within-cell QA and native resolutions remain in source evidence. No subcell QA location is inferred.","Current OSM snapshot, selected LST date, optical date and optional WorldPop2020 are independent. Descriptive spatial overlap does not establish causation, historical morphology or cooling. NDVI is not measured canopy cover; LST is not air temperature or UTCI.","No floor-area ratio, shadow, health-risk or vulnerability model. TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT. No scientific acceptance or external release.","© OpenStreetMap contributors / ODbL; source attribution and share-alike obligations retained. Local RESEARCH only; population export restrictions unchanged."));
            return result;
        } finally {requests.release();}
    }
    private Map<String,Object> density(Query q,String metric) {
        var cells=db.queryForList("WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom), grid AS (SELECT i,j,ST_Intersection(s.geom,g.geom) geom FROM g CROSS JOIN LATERAL ST_SquareGrid(250,g.geom) s WHERE ST_Intersects(s.geom,g.geom)), cells AS (SELECT * FROM grid WHERE ST_Area(geom)>0) SELECT i||':'||j id,ST_AsGeoJSON(ST_Transform(c.geom,4326),9) geometry,ST_Area(c.geom) area,(SELECT count(*) FROM "+BuildingMorphology.from(true)+" WHERE project_id=? AND run_id=? AND o.geom && ST_Transform(c.geom,4326) AND ST_Intersects(o.geom,ST_Transform(c.geom,4326)) AND ST_Area(ST_Intersection(ST_Transform(o.geom,6933),c.geom))>0) count FROM cells c ORDER BY i,j LIMIT 1601",metric,q.projectId(),q.catalogueRunId());
        if(cells.size()>1600) throw new DomainError(422,"Density grid exceeds1600cells; narrow selection");
        var features=new ArrayList<Map<String,Object>>();for(var cell:cells) features.add(Map.of("type","Feature","geometry",jobs.parse((String)cell.get("geometry")),"properties",Map.of("id",cell.get("id"),"count",cell.get("count"),"supportedAreaM2",cell.get("area"),"density",((Number)cell.get("count")).doubleValue()*1000000.0/((Number)cell.get("area")).doubleValue())));
        return Map.of("type","FeatureCollection","features",features);
    }
}

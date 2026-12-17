package org.therma;

import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Shared definitions over retained source tags; parks never substitute for canopy. */
@Component
class VegetationAnalysis {
    static final String VERSION="1.0.0";
    static final String VEGETATION="(tags->>'natural' IN ('wood','scrub','grassland','heath') OR tags->>'landuse' IN ('forest','grass','meadow','orchard','vineyard','plant_nursery'))";
    static final String PARK="(categories ?? 'PARK' OR tags->>'leisure' IN ('park','garden') OR tags->>'landuse'='recreation_ground')";
    static final String FROM="(SELECT o.*,COALESCE("+VEGETATION+",false) vegetation,COALESCE("+PARK+",false) park FROM therma.urban_object o) o";
    private final JdbcTemplate db;
    VegetationAnalysis(JdbcTemplate db) {this.db=db;}
    Map<String,Object> mapped(UUID project,UUID catalogue,String metric,double area) {
        var r=db.queryForMap("WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom),c AS (SELECT o.*,ST_Intersection(ST_Transform(o.geom,6933),g.geom) clipped FROM "+FROM+" CROSS JOIN g WHERE project_id=? AND run_id=? AND (vegetation OR park) AND ST_Intersects(o.geom,ST_Transform(g.geom,4326))) SELECT count(*) FILTER(WHERE vegetation AND ST_Area(clipped)>0) AS \"vegetationPolygonCount\",count(*) FILTER(WHERE park) AS \"parkRecordCount\",count(*) FILTER(WHERE park AND ST_Area(clipped)>0) AS \"parkPolygonCount\",COALESCE(ST_Area(ST_UnaryUnion(ST_Collect(clipped) FILTER(WHERE vegetation AND ST_Area(clipped)>0))),0) AS \"mappedVegetationAreaM2\",COALESCE(sum(ST_Area(clipped)) FILTER(WHERE vegetation),0) AS \"summedVegetationAreaM2\",COALESCE(ST_Area(ST_UnaryUnion(ST_Collect(clipped) FILTER(WHERE park AND ST_Area(clipped)>0))),0) AS \"parkUnionAreaM2\",ST_AsGeoJSON(ST_UnaryUnion(ST_Collect(clipped) FILTER(WHERE vegetation AND ST_Area(clipped)>0)),15) union_metric FROM c",metric,project,catalogue);
        r.put("mappedVegetationRatio",area>0?((Number)r.get("mappedVegetationAreaM2")).doubleValue()/area:null);
        r.put("parkAreaRatio",area>0?((Number)r.get("parkUnionAreaM2")).doubleValue()/area:null);
        r.put("overlapRemovedAreaM2",((Number)r.get("summedVegetationAreaM2")).doubleValue()-((Number)r.get("mappedVegetationAreaM2")).doubleValue());
        r.put("inventoryCompleteness","UNKNOWN");r.put("actualVegetationCoverageRatio",null);r.put("actualVegetationNullReason","INCOMPLETE_TAGGED_INVENTORY_NOT_OBSERVED_TOTAL_COVER");
        r.put("canopyAreaM2",null);r.put("canopyCoverageRatio",null);r.put("vegetationHeightM",null);r.put("treeCount",null);r.put("unsupportedReason","NO_SUITABLE_TREE_CROWN_GEOMETRY_OR_HEIGHT_SOURCE");
        r.put("status",area<=0?"UNAVAILABLE":"AVAILABLE");r.put("nullReason",area<=0?"OUTSIDE_AUTHORIZED_AOI":null);
        if(area<=0) for(String key:List.of("vegetationPolygonCount","parkRecordCount","parkPolygonCount","mappedVegetationAreaM2","summedVegetationAreaM2","parkUnionAreaM2","overlapRemovedAreaM2")) r.put(key,null);
        return r;
    }
    Map<String,Object> historical(UUID project,UUID optical,String metric,double area) {
        var result=new LinkedHashMap<String,Object>();result.put("referenceYear",2021);result.put("evidenceClass","MODELLED");result.put("method","ACCEPTED_100M_CELL_COMPOSITION_WEIGHTED_BY_CLIPPED_EQUAL_AREA; within-cell mixture assumed");
        result.put("classes",List.of());result.put("validClassifiedAreaM2",null);result.put("validCoverageFraction",null);result.put("vegetationAreaEstimateM2",null);result.put("vegetationFractionOfClassifiedSupport",null);
        result.put("status","UNAVAILABLE");result.put("nullReason",optical==null?"MISSING_SOURCE":"OUTSIDE_AUTHORIZED_AOI");
        if(optical==null || area<=0) return result;
        String cte="WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),6933) geom),c AS (SELECT v.class_fractions,v.valid_fraction,ST_Area(ST_Intersection(ST_Transform(t.geom,6933),g.geom)) area FROM therma.vegetation_context_cell v JOIN therma.tile_cell t USING(project_id,run_id,cell_id) CROSS JOIN g WHERE v.project_id=? AND v.run_id=? AND class_fractions IS NOT NULL AND ST_Intersects(t.geom,ST_Transform(g.geom,32640))) ";
        var classes=db.queryForList(cte+"SELECT key code,sum(value::double precision*area) AS \"areaEstimateM2\" FROM c CROSS JOIN LATERAL jsonb_each_text(class_fractions) WHERE area>0 GROUP BY key ORDER BY key",metric,project,optical);
        double valid=classes.stream().mapToDouble(c->((Number)c.get("areaEstimateM2")).doubleValue()).sum();
        double vegetation=classes.stream().filter(c->Set.of("10","20","30","40","90","95","100").contains(c.get("code"))).mapToDouble(c->((Number)c.get("areaEstimateM2")).doubleValue()).sum();
        for(var c:classes) c.put("fractionOfClassifiedSupport",valid>0?((Number)c.get("areaEstimateM2")).doubleValue()/valid:null);
        result.put("classes",classes);result.put("validClassifiedAreaM2",valid);result.put("validCoverageFraction",Math.min(1,valid/area));result.put("vegetationAreaEstimateM2",valid>0?vegetation:null);result.put("vegetationFractionOfClassifiedSupport",valid>0?vegetation/valid:null);
        result.put("status",valid>0?"HISTORICAL_CONTEXT":"UNAVAILABLE");result.put("nullReason",valid>0?null:"NO_ACCEPTED_CLASSIFIED_SUPPORT");return result;
    }
}

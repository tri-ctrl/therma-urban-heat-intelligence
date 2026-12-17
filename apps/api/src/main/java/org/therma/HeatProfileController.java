package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Descriptive selected-component profile; acquisition dates never imply paired inference. */
@RestController
class HeatProfileController {
    private final JdbcTemplate db;
    private final PublishedEvidence evidence;
    private final SpatialContextController contexts;
    HeatProfileController(JdbcTemplate db,PublishedEvidence evidence,SpatialContextController contexts) {
        this.db=db;this.evidence=evidence;this.contexts=contexts;
    }
    static final List<String> LIMITATIONS=List.of(
        "Profile combines separate observation dates; no paired thermal/vegetation or causal inference",
        "WorldCover 2021 and OSM 2026 are historical/current context, not contemporaneous 2023 surface evidence",
        "Component means describe available accepted 100 m cells; they are not air temperature, UTCI or street-scale precision");

    @GetMapping("/api/v1/heat-profiles") @Transactional(readOnly=true,timeout=15)
    Map<String,Object> profile(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,
        @RequestParam UUID hotspotRunId,@RequestParam UUID catalogueRunId,@RequestParam String componentId,
        @RequestParam UUID lstRunId,@RequestParam UUID vegetationRunId,
        @RequestParam(defaultValue="100") int bufferMeters,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        // Context performs membership and exact REAL AOI/source/component checks before any metric read.
        var context=contexts.context(projectId,aoiVersionId,hotspotRunId,catalogueRunId,componentId,bufferMeters,"",1,purpose,auth);
        var thermal=evidence.source(projectId,aoiVersionId,lstRunId,"COG_PREPARE");
        var vegetation=evidence.source(projectId,aoiVersionId,vegetationRunId,"VEGETATION");
        for (var source:List.of(thermal,vegetation)) {
            var summary=source.manifest().path("result").path("summary");
            if (summary.path("gridMeters").asInt()!=100 || !summary.path("analysisCrs").asText().equals("EPSG:32640") || summary.path("sourceAcquiredAt").asText().isBlank())
                throw new DomainError(422,"Profile requires compatible published 100 m metric grids");
        }
        var inherited=new ArrayList<>(LIMITATIONS);
        inherited.addAll(((AnalyticalProductPolicy.Product)context.get("product")).limitations());
        var product=AnalyticalProductPolicy.derive(List.of(
            evidence.source(projectId,aoiVersionId,hotspotRunId,"HOTSPOT_PERSISTENCE"),
            evidence.source(projectId,aoiVersionId,catalogueRunId,"URBAN_OBJECTS"),thermal,vegetation),inherited);
        AnalyticalProductPolicy.requirePurpose(product,purpose);
        var thermalMetric=metric(projectId,hotspotRunId,componentId,lstRunId,thermal.manifest(),"degree_Celsius");
        var vegetationMetric=metric(projectId,hotspotRunId,componentId,vegetationRunId,vegetation.manifest(),"1");
        var persistence=db.queryForMap("""
            SELECT count(*) AS "cellCount",avg(c.median_anomaly_k) AS "meanCellMedianAnomalyK",
              avg(c.persistence) AS "meanCellPersistence",min(c.valid_dates) AS "minimumValidDates"
            FROM therma.hotspot_cell c JOIN therma.hotspot_component h ON h.project_id=c.project_id AND h.run_id=c.run_id
            WHERE h.project_id=? AND h.run_id=? AND h.component_id=?
              AND c.cell_id IN (SELECT jsonb_array_elements_text(h.cell_ids))
            """,projectId,hotspotRunId,componentId);
        var classes=db.queryForList("""
            SELECT fraction.key AS "classCode",sum(fraction.value::double precision*ST_Area(t.geom)) AS "areaM2",
              sum(fraction.value::double precision*ST_Area(t.geom))/h.area_m2 AS "fractionOfComponent"
            FROM therma.vegetation_context_cell c JOIN therma.tile_cell t USING(project_id,run_id,cell_id)
            JOIN therma.hotspot_component h ON h.project_id=c.project_id
            CROSS JOIN LATERAL jsonb_each_text(c.class_fractions) fraction
            WHERE h.project_id=? AND h.run_id=? AND h.component_id=? AND c.run_id=?
              AND c.cell_id IN (SELECT jsonb_array_elements_text(h.cell_ids))
            GROUP BY fraction.key,h.area_m2 ORDER BY fraction.key
            """,projectId,hotspotRunId,componentId,vegetationRunId);
        Map<String,Object> landCover=new LinkedHashMap<>();
        JsonNode original=vegetation.manifest().path("result").path("summary").path("landCover");
        landCover.put("sourceMetadata",original);landCover.put("classes",classes);
        landCover.put("status",classes.isEmpty()?"UNAVAILABLE":"HISTORICAL_CONTEXT");
        landCover.put("nullReason",classes.isEmpty()?"NO_CLASSIFIED_COMPONENT_CELLS":null);
        landCover.put("canopyFraction",null);landCover.put("canopyMissingReason","SUITABLE_CANOPY_DATA_UNAVAILABLE");
        Map<String,Object> result=new LinkedHashMap<>();
        result.put("algorithm",Map.of("id","URBAN_HEAT_PROFILE","version","1.0.0"));
        result.put("componentId",componentId);result.put("projectId",projectId);result.put("aoiVersionId",aoiVersionId);
        result.put("product",product);result.put("thermal",thermalMetric);result.put("vegetation",vegetationMetric);
        result.put("persistence",persistence);result.put("historicalLandCover",landCover);
        result.put("context",context);result.put("pairedInferenceEnabled",false);result.put("limitations",LIMITATIONS);
        return result;
    }
    private Map<String,Object> metric(UUID project,UUID hotspot,String component,UUID run,JsonNode manifest,String unit) {
        var row=db.queryForMap("""
            SELECT count(c.cell_id) AS "matchedCells",count(c.value) AS "validCells",
              sum(c.value*ST_Area(c.geom))/NULLIF(sum(ST_Area(c.geom)) FILTER (WHERE c.value IS NOT NULL),0) AS "areaWeightedMean",
              min(c.value) minimum,max(c.value) maximum,
              CASE WHEN count(c.cell_id)=0 THEN NULL ELSE COALESCE(sum(ST_Area(c.geom)) FILTER (WHERE c.value IS NOT NULL),0)/h.area_m2 END AS "validAreaFraction"
            FROM therma.hotspot_component h LEFT JOIN therma.tile_cell c ON c.project_id=h.project_id AND c.run_id=?
              AND c.cell_id IN (SELECT jsonb_array_elements_text(h.cell_ids))
            WHERE h.project_id=? AND h.run_id=? AND h.component_id=? GROUP BY h.area_m2
            """,run,project,hotspot,component);
        row.put("sourceRunId",run);row.put("sourceAcquiredAt",manifest.path("result").path("summary").path("sourceAcquiredAt").asText());
        row.put("unit",unit);row.put("analysisGridMeters",100);
        row.put("nullReason",((Number)row.get("matchedCells")).longValue()==0?"NO_MATCHING_COMPONENT_GRID_CELLS":row.get("areaWeightedMean")==null?"NO_VALID_COMPONENT_OBSERVATIONS":null);
        row.put("qaMissingReasons",db.queryForList("""
            SELECT c.null_reason reason,count(*) AS "cellCount" FROM therma.tile_cell c
            JOIN therma.hotspot_component h ON h.project_id=c.project_id
            WHERE h.project_id=? AND h.run_id=? AND h.component_id=? AND c.run_id=? AND c.value IS NULL
              AND c.cell_id IN (SELECT jsonb_array_elements_text(h.cell_ids)) GROUP BY c.null_reason ORDER BY c.null_reason
            """,project,hotspot,component,run));
        return row;
    }
}

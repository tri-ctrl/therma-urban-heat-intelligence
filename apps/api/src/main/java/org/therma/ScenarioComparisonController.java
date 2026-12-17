package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
class ScenarioComparisonController {
    private final ScenarioController scenarios;private final JdbcTemplate db;private final ObjectMapper mapper;
    ScenarioComparisonController(ScenarioController scenarios,JdbcTemplate db,ObjectMapper mapper) {this.scenarios=scenarios;this.db=db;this.mapper=mapper;}
    @GetMapping("/api/v1/scenarios/{id}/versions/{other}/comparison") @Transactional(readOnly=true,timeout=10)
    ObjectNode versions(@PathVariable UUID id,@PathVariable UUID other,@RequestParam UUID projectId,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        var a=scenarios.read(id,projectId,purpose,auth);var b=scenarios.read(other,projectId,purpose,auth);
        if(!a.path("scenarioId").equals(b.path("scenarioId"))) throw new DomainError(422,"Select two immutable versions of the same proposal");
        var geometry=db.queryForMap("WITH g AS (SELECT ST_Transform(a.proposal_geom,32640) a,ST_Transform(b.proposal_geom,32640) b FROM therma.scenario_version a JOIN therma.scenario_version b ON b.project_id=a.project_id WHERE a.id=? AND b.id=? AND a.project_id=?) SELECT ST_Area(a) AS \"firstAreaM2\",ST_Area(b) AS \"secondAreaM2\",ST_Area(ST_Intersection(a,b)) AS \"overlapAreaM2\",ST_Area(ST_Difference(b,a)) AS \"addedFootprintM2\",ST_Area(ST_Difference(a,b)) AS \"removedFootprintM2\" FROM g",id,other,projectId);
        var result=mapper.createObjectNode();result.put("classification","USER_PROPOSAL_GEOMETRY_ONLY").put("metricCrs","EPSG:32640").put("publicationStatus","RESEARCH_ONLY");
        result.set("first",a);result.set("second",b);result.set("geometry",mapper.valueToTree(geometry));
        result.putObject("temperatureReduction").putNull("value").put("nullReason","UNCALIBRATED_TEMPERATURE_DELTAS_DISABLED");
        result.putObject("shadeBenefit").putNull("value").put("nullReason","SUITABLE_DSM_AND_PAIRED_FORCING_UNAVAILABLE");return result;
    }
    @GetMapping("/api/v1/scenarios/{id}/comparison") @Transactional(readOnly=true,timeout=10)
    ObjectNode compare(@PathVariable UUID id,@RequestParam UUID projectId,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        var version=scenarios.read(id,projectId,purpose,auth);
        if (version.path("definition").hasNonNull("interventionType"))
            throw new DomainError(422,"Candidate baseline comparison unavailable; use immutable footprint version comparison");
        var geometry=db.queryForMap("""
            WITH g AS (SELECT ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(source_evidence->'candidate'->'sourceObject'->'geometry'),4326),32640) b,
              ST_Transform(proposal_geom,32640) p FROM therma.scenario_version WHERE id=? AND project_id=?)
            SELECT ST_Area(b) "baselineAreaM2",ST_Area(p) "proposalAreaM2",ST_Area(ST_Intersection(b,p)) "overlapAreaM2",
              ST_Area(ST_UnaryUnion(ST_Collect(b,p))) "unionAreaM2",ST_Area(ST_Difference(p,b)) "addedFootprintM2",
              ST_Dimension(b) "baselineDimension" FROM g
            """,id,projectId);
        var result=mapper.createObjectNode();result.put("scenarioVersionId",id.toString()).put("algorithmVersion","1.0.0")
            .put("status","GEOMETRY_AND_ASSUMED_COST_ONLY").put("metricCrs","EPSG:32640").put("publicationStatus","RESEARCH_ONLY");
        result.set("geometry",mapper.valueToTree(geometry));result.set("cost",ScenarioComparison.cost(mapper,version.path("definition").path("parameters")));
        result.set("sourceScenario",version);result.set("product",version.path("product").deepCopy());
        result.putObject("temperatureReduction").putNull("value").put("nullReason","UNCALIBRATED_TEMPERATURE_DELTAS_DISABLED");
        result.putObject("shadeBenefit").putNull("value").put("nullReason","SUITABLE_BASELINE_PROPOSAL_DSM_AND_PAIRED_FORCING_UNAVAILABLE");
        result.putArray("limitations").add("Baseline is the retained mapped object; proposal is user geometry. Union and overlap measure footprint only, never shade, cooling or feasibility")
            .add("Point/line baseline has zero polygon area by definition; this does not indicate missing geometry or absence of an intervention")
            .add("Water and cost inputs are assumptions; no fabricated ROI, benefits or validated scenario");
        return result;
    }
}

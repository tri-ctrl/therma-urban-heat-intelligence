package org.therma;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;
import java.time.Instant;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
class ImpactController {
    record Request(ScenarioInputs.Selection selection,UUID beforeRunId,UUID afterRunId,String controlComponentId,String purpose) {}
    private final HeatProfileController profiles;private final PublishedEvidence evidence;private final JdbcTemplate db;private final ObjectMapper mapper;
    ImpactController(HeatProfileController profiles,PublishedEvidence evidence,JdbcTemplate db,ObjectMapper mapper) {this.profiles=profiles;this.evidence=evidence;this.db=db;this.mapper=mapper;}
    @PostMapping("/api/v1/impact/evaluate") @Transactional(readOnly=true,timeout=20)
    ObjectNode evaluate(@RequestBody Request request,Authentication auth) {
        var s=request.selection();ScenarioInputs.validateSelection(s);
        var profile=mapper.valueToTree(profiles.profile(s.projectId(),s.aoiVersionId(),s.hotspotRunId(),s.catalogueRunId(),s.componentId(),s.lstRunId(),s.vegetationRunId(),s.bufferMeters(),request.purpose()==null?"RESEARCH":request.purpose(),auth));
        var result=mapper.createObjectNode();result.put("status","NOT_EVALUATED").put("algorithmVersion","1.0.0").put("publicationStatus","RESEARCH_ONLY").putNull("jobId");
        result.set("sourceProfile",profile);result.set("product",profile.path("product").deepCopy());
        var before=observation(s,request.beforeRunId());var after=observation(s,request.afterRunId());
        if(before!=null && after!=null && !Instant.parse(before.path("sourceAcquiredAt").asText()).isBefore(Instant.parse(after.path("sourceAcquiredAt").asText())))
            throw new DomainError(422,"Before and after observations must have distinct increasing native timestamps");
        result.set("beforeObservation",before);result.set("afterObservation",after);
        var missing=result.putArray("missingInputs");
        if(before==null)missing.add("BEFORE_OBSERVATION_NOT_SELECTED");if(after==null)missing.add("AFTER_OBSERVATION_NOT_SELECTED");
        if(request.controlComponentId()!=null) {
            SpatialContextController.validate(0,request.controlComponentId(),"",1);
            if(request.controlComponentId().equals(s.componentId()))throw new DomainError(422,"Target cannot serve as its own control");
            var rows=db.queryForList("SELECT component_id,area_m2,ST_AsGeoJSON(ST_Transform(geom,4326)) geometry FROM therma.hotspot_component WHERE project_id=? AND run_id=? AND component_id=?",s.projectId(),s.hotspotRunId(),request.controlComponentId());
            if(rows.size()!=1)throw new DomainError(404,"Control candidate outside selected published scope");
            var control=result.putObject("controlCandidate");control.put("componentId",request.controlComponentId()).put("approvalStatus","NOT_REVIEWED");
            control.set("geometry",parse((String)rows.getFirst().get("geometry")));control.put("areaM2",((Number)rows.getFirst().get("area_m2")).doubleValue());
        } else result.putNull("controlCandidate");
        missing.add("APPROVED_MATCHED_CONTROLS_UNAVAILABLE").add("VERIFIED_INTERVENTION_DATES_AND_BEFORE_AFTER_SERIES_UNAVAILABLE")
            .add("REVIEWED_COMPARABILITY_PRETRENDS_CONFOUNDING_AND_SPILLOVER_UNAVAILABLE");
        result.putObject("impactDeltaK").putNull("value").put("unit","K").put("nullReason","INSUFFICIENT_APPROVED_CONTROLS_AND_PERIOD_EVIDENCE");
        result.putObject("uncertainty").putNull("lowerK").putNull("upperK").put("nullReason","REVIEWED_DATE_BLOCK_SERIES_AND_RESAMPLING_POLICY_UNAVAILABLE");
        result.put("independentValidation","NOT_PERFORMED");
        result.putArray("requiredSources").add("Documented intervention geometry and actual implementation dates")
            .add("Time/sensor/season/weather/surface comparable treated and approved control series; pre-trends, confounding and spillover review")
            .add("Sufficient dated blocks and reviewed resampling protocol for an uncertainty interval");
        result.putArray("limitations").add("Selecting observed dates and mapped control geometry does not approve matching or causal identification")
            .add("No impact, cooling or comfort effect is inferred. Scalar synthetic DiD tests validate arithmetic only");
        return result;
    }
    private JsonNode observation(ScenarioInputs.Selection s,UUID run) {
        if(run==null)return null;var source=evidence.source(s.projectId(),s.aoiVersionId(),run,"COG_PREPARE");var summary=source.manifest().path("result").path("summary");
        var node=mapper.createObjectNode();node.put("runId",run.toString()).put("manifestSha256",source.manifestSha256())
            .put("sourceAcquiredAt",summary.path("sourceAcquiredAt").asText()).put("unit","degree_Celsius").put("analysisGridMeters",summary.path("gridMeters").asInt());
        node.set("sourceSummary",summary.deepCopy());return node;
    }
    private JsonNode parse(String json) {try{return mapper.readTree(json);}catch(Exception ex){throw new IllegalStateException("Stored control geometry invalid",ex);}}
}

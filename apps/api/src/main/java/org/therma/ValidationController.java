package org.therma;
import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
class ValidationController {
    record Request(ScenarioInputs.Selection selection,String purpose) {}
    private final HeatProfileController profiles;private final ObjectMapper mapper;
    ValidationController(HeatProfileController profiles,ObjectMapper mapper) {this.profiles=profiles;this.mapper=mapper;}
    @PostMapping("/api/v1/validation/status") @Transactional(readOnly=true,timeout=15)
    ObjectNode status(@RequestBody Request request,Authentication auth) {
        var s=request.selection();ScenarioInputs.validateSelection(s);
        return summarize(mapper,mapper.valueToTree(profiles.profile(s.projectId(),s.aoiVersionId(),s.hotspotRunId(),s.catalogueRunId(),s.componentId(),s.lstRunId(),s.vegetationRunId(),s.bufferMeters(),request.purpose()==null?"RESEARCH":request.purpose(),auth)));
    }
    static ObjectNode summarize(ObjectMapper mapper,JsonNode profile) {
        var result=mapper.createObjectNode();result.put("algorithmVersion","1.0.0").put("publicationStatus","RESEARCH_ONLY")
            .put("independentValidation","NOT_PERFORMED").put("restrictedReleaseAllowed",false);
        result.set("sourceProfile",profile.deepCopy());result.set("product",profile.path("product").deepCopy());
        result.putObject("reproducibility").put("status","PUBLISHED_MANIFESTS_AVAILABLE")
            .put("sourceCount",profile.path("product").path("provenance").size()).put("reexecution","NOT_PERFORMED_BY_THIS_STATUS_CHECK");
        result.putObject("independentReference").put("status","NOT_PERFORMED").putNull("matchedSampleSize")
            .putNull("biasK").putNull("maeK").putNull("rmseK").put("nullReason","SUITABLE_INDEPENDENT_TIME_FOOTPRINT_REFERENCE_UNAVAILABLE");
        result.putArray("unmetGates").add("ACQUISITION_COMPARABILITY_NOT_APPROVED").add("QUALIFIED_SCIENTIFIC_REVIEW_PENDING")
            .add("INDEPENDENT_VALIDATION_NOT_PERFORMED").add("RESTRICTED_RELEASE_APPROVAL_ABSENT");
        result.putArray("requiredSources").add("Suitable independent LST product or calibrated surface radiometer matched in time, footprint and QA")
            .add("Independent shadow comparison with adequate geometry and optical/forcing context")
            .add("Approved population/feasibility normalization and treated/control series for corresponding products");
        result.putArray("limitations").add("Software fixtures, native manifest hashes and repeatable outputs do not independently validate scientific findings")
            .add("Station air temperature cannot validate surface LST or stand in for a comfort reference")
            .add("No trusted approval registry is configured; source labels and client assertions cannot promote review or release");
        return result;
    }
}

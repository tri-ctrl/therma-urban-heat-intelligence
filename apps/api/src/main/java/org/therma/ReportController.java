package org.therma;
import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.time.Instant;
import java.util.*;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
@RestController
class ReportController {
    record Request(ScenarioInputs.Selection selection,List<UUID> scenarioVersionIds,String purpose) {}
    private final HeatProfileController profiles;private final PriorityController priorities;private final ImpactController impacts;private final ProjectAccess access;private final ObjectMapper mapper;
    ReportController(HeatProfileController profiles,PriorityController priorities,ImpactController impacts,ProjectAccess access,ObjectMapper mapper) {this.profiles=profiles;this.priorities=priorities;this.impacts=impacts;this.access=access;this.mapper=mapper;}
    @PostMapping("/api/v1/reports") @Transactional(timeout=25)
    ObjectNode export(@RequestBody Request request,Authentication auth) {
        var s=request.selection();ScenarioInputs.validateSelection(s);String purpose=request.purpose()==null?"RESEARCH_EXPORT":request.purpose();
        var profile=mapper.valueToTree(profiles.profile(s.projectId(),s.aoiVersionId(),s.hotspotRunId(),s.catalogueRunId(),s.componentId(),s.lstRunId(),s.vegetationRunId(),s.bufferMeters(),purpose,auth));
        var content=mapper.createObjectNode();content.put("schemaVersion","1.0.0").put("dataMode","REAL").put("exportClass","RESEARCH_ONLY")
            .put("title","THERMA exploratory research evidence").put("independentValidation","NOT_PERFORMED");
        content.set("selection",mapper.valueToTree(s));content.set("profile",profile);
        content.set("diagnosis",HeatDiagnosis.evidenceSummary(profile));content.set("exposure",ExposureSummary.summarize(profile));
        content.set("validation",ValidationController.summarize(mapper,profile));
        content.set("impact",impacts.evaluate(new ImpactController.Request(s,null,null,null,purpose),auth));
        var ids=request.scenarioVersionIds()==null?List.<UUID>of():request.scenarioVersionIds();
        if(ids.size()>10)throw new DomainError(422,"At most10proposal versions per export");
        if(ids.isEmpty())content.putNull("priorityScreening").put("priorityNullReason","NO_PROPOSAL_VERSIONS_SELECTED");
        else {
            var priority=priorities.evaluate(new PriorityController.Request(s.projectId(),ids,new PriorityEngine.Weights(.4,.35,.25),purpose),auth);
            for(var comparison:priority.path("sourceComparisons")) {
                var selection=comparison.path("sourceScenario").path("definition").path("selection");
                for(String key:List.of("aoiVersionId","hotspotRunId","catalogueRunId","lstRunId","vegetationRunId","bufferMeters"))
                    if(!selection.path(key).equals(content.path("selection").path(key)))throw new DomainError(422,"Export proposals must share selected AOI/source/buffer scope");
            }
            content.set("priorityScreening",priority);content.putNull("priorityNullReason");
        }
        content.putArray("limitations").add("Research evidence only; no scientific/operational endorsement, causal cooling or personal heat-risk inference")
            .add("Observed LST, air temperature and UTCI are distinct; no uncalibrated temperature reduction")
            .add("Original source dates, QA, resolution, licences and manifest hashes remain in profile/product/scenario evidence")
            .add("User proposal geometry and cost/water assumptions remain separate from observations; missing values remain null");
        var report=ReportDocument.envelope(mapper,content);UUID id=UUID.randomUUID();report.put("reportId",id.toString()).put("generatedAt",Instant.now().toString());
        access.audit(s.projectId(),auth,"RESEARCH_REPORT_EXPORTED",id);return report;
    }
}

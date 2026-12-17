package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
class PriorityController {
    record Request(UUID projectId,List<UUID> scenarioVersionIds,PriorityEngine.Weights weights,String purpose) {}
    private final ScenarioComparisonController comparisons;private final ObjectMapper mapper;
    PriorityController(ScenarioComparisonController comparisons,ObjectMapper mapper) {this.comparisons=comparisons;this.mapper=mapper;}
    @PostMapping("/api/v1/priorities/evaluate") @Transactional(readOnly=true,timeout=25)
    ObjectNode evaluate(@RequestBody Request request,Authentication auth) {
        PriorityEngine.validate(request.weights());
        if(request.projectId()==null || request.scenarioVersionIds()==null || request.scenarioVersionIds().isEmpty() || request.scenarioVersionIds().size()>20
            || request.scenarioVersionIds().stream().anyMatch(Objects::isNull) || request.scenarioVersionIds().stream().distinct().count()!=request.scenarioVersionIds().size())
            throw new DomainError(422,"Select1–20 distinct scoped proposal versions");
        var inputs=new ArrayList<PriorityEngine.Candidate>();var sources=new ArrayList<JsonNode>();JsonNode selection=null;
        for(var id:request.scenarioVersionIds()) {
            var source=comparisons.compare(id,request.projectId(),request.purpose()==null?"RESEARCH":request.purpose(),auth);
            var s=(ObjectNode)source.path("sourceScenario").path("definition").path("selection").deepCopy();s.remove("componentId");
            if(selection!=null && !selection.equals(s)) throw new DomainError(422,"Priority comparison requires the same AOI, source runs and buffer");selection=s;
            var heat=source.path("sourceScenario").path("sourceEvidence").path("profile").path("persistence").path("meanCellPersistence");
            inputs.add(new PriorityEngine.Candidate(id.toString(),heat.isNumber()?heat.doubleValue():null,null,null));sources.add(source);
        }
        var result=PriorityEngine.evaluate(mapper,inputs,request.weights());result.put("projectId",request.projectId().toString()).put("publicationStatus","RESEARCH_ONLY");
        result.set("product",sources.getFirst().path("product").deepCopy());result.set("sourceComparisons",mapper.valueToTree(sources));
        result.putObject("metricDefinitions").put("heat","Mean exploratory hotspot persistence; fixed dimensionless0–1 domain")
            .put("exposure","Unavailable: licensed population proxy and approved fixed normalization absent")
            .put("feasibility","Unavailable: verified site constraints and reviewed feasibility ratings absent");
        result.putArray("limitations").add("Policy screening, not personal/medical risk or an authoritative investment decision")
            .add("All three metrics remain mandatory even when their weight is zero; missing metrics never become zero scores")
            .add("Sensitivity compares current weights and three explicitly labelled single-criterion policy extremes; ranks use a stable UUID tie break")
            .add("Geometry/cost assumptions cannot substitute for missing feasibility, population or validated benefits");
        return result;
    }
}

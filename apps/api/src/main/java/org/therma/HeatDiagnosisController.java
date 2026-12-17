package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.UUID;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Uses the existing scoped profile boundary; clients cannot submit approval or observations. */
@RestController
class HeatDiagnosisController {
    private final HeatProfileController profiles;
    private final ObjectMapper mapper;
    HeatDiagnosisController(HeatProfileController profiles,ObjectMapper mapper) {
        this.profiles=profiles;this.mapper=mapper;
    }
    @GetMapping("/api/v1/heat-diagnoses") @Transactional(readOnly=true,timeout=15)
    ObjectNode diagnosis(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,
        @RequestParam UUID hotspotRunId,@RequestParam UUID catalogueRunId,@RequestParam String componentId,
        @RequestParam UUID lstRunId,@RequestParam UUID vegetationRunId,
        @RequestParam(defaultValue="100") int bufferMeters,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        var profile=profiles.profile(projectId,aoiVersionId,hotspotRunId,catalogueRunId,componentId,
            lstRunId,vegetationRunId,bufferMeters,purpose,auth);
        return HeatDiagnosis.evidenceSummary(mapper.valueToTree(profile));
    }
}

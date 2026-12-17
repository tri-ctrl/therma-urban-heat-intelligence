package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.UUID;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
class ExposureController {
    private final HeatProfileController profiles;
    private final ObjectMapper mapper;
    ExposureController(HeatProfileController profiles,ObjectMapper mapper) {this.profiles=profiles;this.mapper=mapper;}
    @GetMapping("/api/v1/exposure-summaries") @Transactional(readOnly=true,timeout=15)
    ObjectNode summary(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,
        @RequestParam UUID hotspotRunId,@RequestParam UUID catalogueRunId,@RequestParam String componentId,
        @RequestParam UUID lstRunId,@RequestParam UUID vegetationRunId,
        @RequestParam(defaultValue="100") int bufferMeters,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        return ExposureSummary.summarize(mapper.valueToTree(profiles.profile(projectId,aoiVersionId,hotspotRunId,catalogueRunId,
            componentId,lstRunId,vegetationRunId,bufferMeters,purpose,auth)));
    }
}

package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.*;
import org.springframework.web.bind.annotation.*;

/** Compute the common authorized profile/context once for linked descriptive panels. */
@RestController
class StudyAnalysisController {
    private final HeatProfileController profiles;
    private final ObjectMapper mapper;
    StudyAnalysisController(HeatProfileController profiles,ObjectMapper mapper) {this.profiles=profiles;this.mapper=mapper;}
    @GetMapping("/api/v1/study/analysis")
    @Transactional(readOnly=true,timeout=15,isolation=Isolation.REPEATABLE_READ)
    Map<String,Object> analysis(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,
        @RequestParam UUID hotspotRunId,@RequestParam UUID catalogueRunId,@RequestParam String componentId,
        @RequestParam UUID lstRunId,@RequestParam UUID vegetationRunId,
        @RequestParam(defaultValue="100") int bufferMeters,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        var profile=profiles.profile(projectId,aoiVersionId,hotspotRunId,catalogueRunId,componentId,lstRunId,vegetationRunId,bufferMeters,purpose,auth);
        var json=mapper.valueToTree(profile);
        return Map.of("profile",profile,"diagnosis",HeatDiagnosis.evidenceSummary(json),"exposure",ExposureSummary.summarize(json));
    }
}

package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ExposureSummaryTest {
    @Test void facilitiesRemainSeparateFromPopulationAndUnknownOccupancy() throws Exception {
        // Explicit synthetic source-record fixture, not real exposure evidence.
        var p=(ObjectNode)new ObjectMapper().readTree("""
            {"componentId":"SYNTHETIC","product":{"state":"EXPLORATORY","operationalUse":false},
             "context":{"objectCount":3,"categories":[{"category":"SCHOOL","objectCount":2,"unionLengthM":0},
                {"category":"PEDESTRIAN_PATH","objectCount":1,"unionLengthM":42}]}}
            """);
        var result=ExposureSummary.summarize(p);
        assertEquals(2,result.path("facilityIndicators").get(0).path("mappedObjectCount").asInt());
        assertEquals(0,result.path("facilityIndicators").get(1).path("mappedObjectCount").asInt());
        assertEquals(42,result.path("facilityIndicators").get(3).path("unionLengthM").asDouble());
        assertTrue(result.path("residentialPopulationProxy").path("value").isNull());
        assertTrue(result.path("occupancy").path("value").isNull());
        assertTrue(result.path("personHours").path("value").isNull());
        assertEquals(p,result.path("sourceProfile"));
        p.remove("context");
        assertTrue(ExposureSummary.summarize(p).path("facilityIndicators").get(0).path("mappedObjectCount").isNull());
        assertThrows(DomainError.class,()->ExposureSummary.summarize(new ObjectMapper().createObjectNode()));
    }
}

package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class RecommendationEngineTest {
    private final ObjectMapper mapper=new ObjectMapper();
    private final RecommendationEngine engine=new RecommendationEngine();
    private ObjectNode profile() throws Exception {
        return (ObjectNode)mapper.readTree("""
            {"componentId":"SYNTHETIC_TEST", "product":{"state":"EXPLORATORY","reviewStatus":"PENDING",
            "independentValidation":"NOT_PERFORMED","operationalUse":false,"limitations":["weather NOT_ESTABLISHED"]},
            "thermal":{"areaWeightedMean":0},"historicalLandCover":{"canopyFraction":null},
            "context":{"coverage":{"withinRetainedAOIFraction":0.6,"sourceCompletenessFraction":null}}}
            """);
    }
    private ObjectNode object(String category) throws Exception {
        var row=(ObjectNode)mapper.readTree("""
            {"id":"SYNTHETIC-object", "sourceId":"SYNTHETIC-source", "categories":[],
             "geometry":{"type":"Point","coordinates":[54.4,24.4]},"clippedAreaM2":0,"clippedLengthM":0}
            """);
        row.withArray("categories").add(category);return row;
    }
    @Test void objectSpecificMatchesPreserveLineageSupportAndMissingConstraints() throws Exception {
        var source=profile();var objects=mapper.createArrayNode().add(object("PEDESTRIAN_PATH")).add(object("BUILDING"));
        var result=engine.screen(source,objects,engine.rules("1.0.0",""),"SYNTHETIC-next");
        assertEquals(2,result.path("candidates").size());
        assertEquals(source,result.path("sourceProfile"));assertEquals(source.path("product"),result.path("product"));
        assertFalse(result.path("authoritativeRecommendation").asBoolean());
        assertEquals(64,result.path("ruleSet").path("sha256").asText().length());
        for (var candidate:result.path("candidates")) {
            assertEquals("REQUIRES_CHECKS",candidate.path("status").asText());
            assertTrue(candidate.path("feasibility").path("value").isNull());
            assertTrue(candidate.path("waterAssumption").path("value").isNull());
            assertTrue(candidate.path("maintenanceAssumption").path("value").isNull());
            assertTrue(candidate.path("temperatureReduction").path("value").isNull());
            assertEquals(5,candidate.path("requiredChecks").size());
            for (var check:candidate.path("requiredChecks")) {
                assertTrue(check.path("value").isNull());assertEquals("UNKNOWN",check.path("status").asText());
                assertFalse(check.path("nullReason").asText().isBlank());assertFalse(check.path("requiredSource").asText().isBlank());
            }
        }
        assertEquals(result,engine.screen(source,objects,engine.rules("1.0.0",""),"SYNTHETIC-next"));
    }
    @Test void absentMappedCategoryIsNotFeasibilityOrConfirmedAbsence() throws Exception {
        var result=engine.screen(profile(),mapper.createArrayNode().add(object("OTHER")),engine.rules("1.0.0",""),null);
        assertEquals("NO_MAPPED_MATCH_ON_PAGE",result.path("status").asText());
        assertTrue(result.path("candidates").isEmpty());assertTrue(result.path("nextCursor").isNull());
        assertTrue(result.path("limitations").toString().contains("not confirmed absence"));
    }
    @Test void ruleSelectionIsVersionedAndRejectsUnknownRules() throws Exception {
        var rules=engine.rules("1.0.0","ROOF_MATERIAL,PATH_CANOPY");assertEquals(2,rules.size());
        var objects=mapper.createArrayNode().add(object("BUS_STOP"));
        assertTrue(engine.screen(profile(),objects,rules,null).path("candidates").isEmpty());
        assertThrows(DomainError.class,()->engine.rules("9.0.0",""));
        assertThrows(DomainError.class,()->engine.rules("1.0.0","FORGED_APPROVAL"));
        assertThrows(DomainError.class,()->engine.rules("1.0.0",","));
    }
    @Test void missingObjectEvidenceCannotBecomeDefaults() throws Exception {
        var missing=object("PARK");missing.remove("categories");
        assertThrows(DomainError.class,()->engine.screen(profile(),mapper.createArrayNode().add(missing),engine.rules("1.0.0",""),null));
        assertThrows(DomainError.class,()->engine.screen(mapper.createObjectNode(),mapper.createArrayNode(),engine.rules("1.0.0",""),null));
    }
}

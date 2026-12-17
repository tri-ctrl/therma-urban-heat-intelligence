package org.therma;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class HeatDiagnosisTest {
    private ObjectNode fixture() throws Exception {
        return (ObjectNode)new ObjectMapper().readTree("""
          {"componentId":"SYNTHETIC_TEST","pairedInferenceEnabled":false,
           "product":{"state":"EXPLORATORY","operationalUse":false,"limitations":["Weather NOT_ESTABLISHED"],"provenance":[{"runId":"SYNTHETIC-source"}]},
           "thermal":{"areaWeightedMean":42,"sourceAcquiredAt":"2023-09-24T06:46:36Z","unit":"degree_Celsius"},
           "vegetation":{"areaWeightedMean":-0.2,"sourceAcquiredAt":"2023-09-30T07:02:46Z","unit":"1"}}
          """);
    }
    @Test void descriptiveEvidenceNeverBecomesAnAssociationOrScientificPromotion() throws Exception {
        var p=fixture();var result=HeatDiagnosis.evidenceSummary(p);
        assertEquals("RESEARCH_ONLY",result.path("publicationStatus").asText());
        assertEquals(p.path("product"),result.path("product"));
        assertEquals(p,result.path("sourceProfile"));
        assertEquals(-0.2,result.path("findings").get(1).path("value").asDouble());
        assertTrue(result.path("vegetationHeatAssociation").path("coefficient").isNull());
        assertEquals("PAIRED_INFERENCE_DISABLED",result.path("vegetationHeatAssociation").path("nullReason").asText());
        assertFalse(result.path("causalInferenceEnabled").asBoolean());
        assertEquals("2023-09-30T07:02:46Z",result.path("findings").get(1).path("sourceEvidence").path("sourceAcquiredAt").asText());
    }
    @Test void missingMetricStaysNullWithReasonAndKnownZeroRemainsZero() throws Exception {
        var p=fixture();((ObjectNode)p.path("thermal")).putNull("areaWeightedMean").put("nullReason","NO_VALID_COMPONENT_OBSERVATIONS");
        ((ObjectNode)p.path("vegetation")).put("areaWeightedMean",0);
        var r=HeatDiagnosis.evidenceSummary(p);
        assertTrue(r.path("findings").get(0).path("value").isNull());
        assertEquals("NO_VALID_COMPONENT_OBSERVATIONS",r.path("findings").get(0).path("nullReason").asText());
        assertEquals(0,r.path("findings").get(1).path("value").asDouble());
        p.put("pairedInferenceEnabled",true);
        assertEquals("REVIEWED_PAIRED_SAMPLE_AND_METHOD_UNAVAILABLE",HeatDiagnosis.evidenceSummary(p).path("vegetationHeatAssociation").path("nullReason").asText());
    }
    @Test void missingEvidenceFailsClosed() {
        assertThrows(DomainError.class,()->HeatDiagnosis.evidenceSummary(new ObjectMapper().createObjectNode()));
    }
    @Test void spatialCooccurrencePreservesMeasuredZeroAndUnknownCompleteness() throws Exception {
        var p=fixture();p.putObject("context").put("objectCount",0).put("bufferMeters",100);
        var result=HeatDiagnosis.evidenceSummary(p);
        var mapped=result.path("mappedContextAssociation");
        assertEquals(0,mapped.path("mappedObjectCount").asLong());
        assertEquals("SPATIAL_COOCCURRENCE",mapped.path("method").asText());
        assertEquals("UNKNOWN",mapped.path("sourceCompleteness").asText());
        assertFalse(mapped.path("historicalAlignment").asBoolean());
        assertEquals(p.path("context"),mapped.path("sourceEvidence"));
        assertTrue(result.path("predictiveModel").path("maeC").isNull());
        p.remove("context");
        mapped=HeatDiagnosis.evidenceSummary(p).path("mappedContextAssociation");
        assertTrue(mapped.path("mappedObjectCount").isNull());
        assertEquals("MAPPED_CONTEXT_UNAVAILABLE",mapped.path("nullReason").asText());
    }
}

package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ScenarioComparisonTest {
    @Test void unknownCostsAreNullAndLegacyTotalCannotReplaceMissingQuantityUnitAndSources() throws Exception {
        var m=new ObjectMapper();var p=m.readTree("{\"assumedCostAed\":1234}");var r=ScenarioComparison.cost(m,p);
        assertTrue(r.path("value").isNull());assertEquals(5,r.path("missingInputs").size());
    }
    @Test void decimalCostUsesExplicitDateSourceUnitAndZeroIsAnExplicitAssumption() throws Exception {
        var m=new ObjectMapper();var p=m.readTree("""
            {"costQuantity":3,"unitCostAed":0.335,"costUnit":"item","costDate":"2026-12-06","costSource":"SYNTHETIC arithmetic fixture"}
            """);
        assertEquals("1.01",ScenarioComparison.cost(m,p).path("value").asText());
        ((com.fasterxml.jackson.databind.node.ObjectNode)p).put("unitCostAed",0);
        assertEquals(0,ScenarioComparison.cost(m,p).path("value").asDouble());
        ((com.fasterxml.jackson.databind.node.ObjectNode)p).putNull("costDate");
        assertTrue(ScenarioComparison.cost(m,p).path("value").isNull());
    }
}

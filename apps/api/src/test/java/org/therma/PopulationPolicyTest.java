package org.therma;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
class PopulationPolicyTest {
    @Test void sourceAndLicenceAreFixedAndLocalOnly() {
        var p=PopulationController.product();
        assertEquals(2020,p.path("referenceYear").asInt());assertEquals(44823410,p.path("byteSize").asLong());
        assertTrue(p.path("localResearchAllowed").asBoolean());assertFalse(p.path("redistributionAllowed").asBoolean());assertFalse(p.path("exportAllowed").asBoolean());
        assertTrue(p.path("license").asText().contains("ODbL"));assertTrue(p.path("sha256").asText().matches("[a-f0-9]{64}"));
    }
    @Test void exportsAndRestrictedReleaseCannotBeRequestedAsLocalResearch() {
        assertDoesNotThrow(()->PopulationController.localPurpose(null));assertDoesNotThrow(()->PopulationController.localPurpose("RESEARCH"));
        for(String p:new String[]{"RESEARCH_EXPORT","SCIENTIFIC_RELEASE","OPERATIONAL_RELEASE","REALTIME"})assertThrows(DomainError.class,()->PopulationController.localPurpose(p));
    }
}

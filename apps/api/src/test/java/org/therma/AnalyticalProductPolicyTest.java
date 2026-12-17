package org.therma;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class AnalyticalProductPolicyTest {
    @Test void downstreamRetainsEntireSourceSummaryAndCannotPromoteStatus() throws Exception {
        var summary=new ObjectMapper().readTree("{\"algorithm\":{\"id\":\"SYNTHETIC_TEST\"},\"result\":{\"summary\":{\"warnings\":[\"No weather policy\"],\"nativeTime\":\"2023-06-04T06:46:01.6110179Z\",\"publicationStatus\":\"INDEPENDENTLY_VALIDATED\"}}}");
        var p=AnalyticalProductPolicy.derive(List.of(new AnalyticalProductPolicy.Source(UUID.randomUUID(),"a".repeat(64),summary)));
        assertEquals(AnalyticalProductPolicy.State.EXPLORATORY,p.state());
        assertFalse(p.operationalUse());assertEquals("NOT_PERFORMED",p.independentValidation());
        assertTrue(p.limitations().contains("No weather policy"));
        assertEquals(summary.path("result").path("summary"),p.provenance().getFirst().get("sourceSummary"));
        assertDoesNotThrow(()->AnalyticalProductPolicy.requirePurpose(p,"RESEARCH_EXPORT"));
        assertThrows(DomainError.class,()->AnalyticalProductPolicy.requirePurpose(p,"SCIENTIFIC_RELEASE"));
        assertThrows(DomainError.class,()->AnalyticalProductPolicy.requirePurpose(p,"OPERATIONAL_RELEASE"));
        assertThrows(DomainError.class,()->AnalyticalProductPolicy.requirePurpose(p,"validated"));
    }
    @Test void missingInputsCannotBecomeZeroOrUsableProduct() {
        var p=AnalyticalProductPolicy.derive(List.of());
        assertEquals(AnalyticalProductPolicy.State.UNAVAILABLE,p.state());
        assertThrows(DomainError.class,()->AnalyticalProductPolicy.requirePurpose(p,"RESEARCH"));
    }
    @Test void comparabilityPolicyLabelsCannotAuthorizeRestrictedRelease() throws Exception {
        for (String status:List.of("DRAFT","PENDING_REVIEW","APPROVED","REJECTED","SUPERSEDED")) {
            var manifest=new ObjectMapper().createObjectNode();
            var summary=manifest.putObject("result").putObject("summary");
            summary.putObject("comparabilityPolicy").put("status",status).put("scientificAcceptanceAllowed",true);
            summary.put("reviewStatus","APPROVED");
            var product=AnalyticalProductPolicy.derive(List.of(new AnalyticalProductPolicy.Source(UUID.randomUUID(),"a".repeat(64),manifest)));
            assertEquals(AnalyticalProductPolicy.State.EXPLORATORY,product.state());
            assertDoesNotThrow(()->AnalyticalProductPolicy.requirePurpose(product,"RESEARCH"));
            assertThrows(DomainError.class,()->AnalyticalProductPolicy.requirePurpose(product,"SCIENTIFIC_RELEASE"));
            assertThrows(DomainError.class,()->AnalyticalProductPolicy.requirePurpose(product,"OPERATIONAL_RELEASE"));
        }
    }
}

package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class IngestionConfigTest {
    private final ObjectMapper json=new ObjectMapper();
    @Test void lstCannotChangeApprovedGridOrAcceptAmbiguousBoundaryPolicy() throws Exception {
        assertDoesNotThrow(()->IngestionController.validateLst(json.readTree("{}")));
        assertThrows(DomainError.class,()->IngestionController.validateLst(json.readTree("{\"gridMeters\":30}")));
        assertThrows(DomainError.class,()->IngestionController.validateLst(json.readTree("{\"excludeBoundaryCells\":1}")));
    }
    @Test void acquisitionCannotExpandApprovedScopeOrAcceptInvalidScientificParameters() throws Exception {
        var study=json.readTree("{\"startDate\":\"2023-01-01\",\"endDate\":\"2026-12-31\"}");
        assertDoesNotThrow(()->IngestionController.validateConfig(json.readTree("{}"),study));
        assertDoesNotThrow(()->IngestionController.validateConfig(json.readTree("{\"referenceDatetime\":\"2023-09-24T06:46:36.654178Z\",\"sentinelMatchDays\":15}"),study));
        for (String config:new String[]{"{\"startDate\":\"2022-12-31\"}","{\"endDate\":\"2027-01-01\"}","{\"gridMeters\":30}","{\"maxScenes\":false}","{\"minValidFraction\":1.01}","{\"maxPages\":0}"}) {
            var parsed=json.readTree(config);
            assertThrows(DomainError.class,()->IngestionController.validateConfig(parsed,study));
        }
    }
}

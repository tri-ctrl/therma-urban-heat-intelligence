package org.therma;

import static org.junit.jupiter.api.Assertions.*;
import java.util.*;
import org.junit.jupiter.api.Test;

class VegetationIntelligenceTest {
    private VegetationIntelligenceController.Query query(String purpose,VegetationIntelligenceController.Thresholds thresholds) {
        return new VegetationIntelligenceController.Query(UUID.randomUUID(),UUID.randomUUID(),UUID.randomUUID(),null,null,null,null,100,null,null,null,purpose,thresholds);
    }
    @Test void explicitThresholdsKeepZeroAndNegativeNdviValidWithoutMissingAsZero() {
        assertDoesNotThrow(()->VegetationIntelligenceController.validate(query("RESEARCH",new VegetationIntelligenceController.Thresholds(0.,-1.,null,0.))));
        assertDoesNotThrow(()->VegetationIntelligenceController.validate(query("RESEARCH",null)));
        assertThrows(DomainError.class,()->VegetationIntelligenceController.validate(query("RESEARCH",new VegetationIntelligenceController.Thresholds(null,null,null,null))));
        for(double n:List.of(-.1,1.1,Double.NaN,Double.POSITIVE_INFINITY))assertThrows(DomainError.class,()->VegetationIntelligenceController.validate(query("RESEARCH",new VegetationIntelligenceController.Thresholds(n,null,null,null))));
        assertThrows(DomainError.class,()->VegetationIntelligenceController.validate(query("RESEARCH",new VegetationIntelligenceController.Thresholds(null,null,null,-1.))));
    }
    @Test void engineeringApprovalDoesNotAuthorizeReleaseOrExport() {
        for(String purpose:List.of("RESEARCH_EXPORT","SCIENTIFIC_RELEASE","OPERATIONAL_RELEASE",""))assertThrows(DomainError.class,()->VegetationIntelligenceController.validate(query(purpose,null)));
        assertThrows(DomainError.class,()->VegetationIntelligenceController.validate(null));
    }
}

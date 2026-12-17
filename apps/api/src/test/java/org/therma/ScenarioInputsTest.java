package org.therma;

import java.util.UUID;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ScenarioInputsTest {
    private final UUID id=UUID.fromString("00000000-0000-0000-0000-000000000001");
    private ScenarioInputs.Selection selection() {return new ScenarioInputs.Selection(id,id,id,id,"a".repeat(64),id,id,100);}
    private ScenarioInputs.Parameters parameters(Double height,Double trans,String time,String date) {
        return new ScenarioInputs.Parameters(height,null,trans,null,null,null,date,null,time,null,null,null);
    }
    @Test void missingAssumptionsRemainNullAndNeverBecomeZeroOrApproval() {
        var p=parameters(null,null,null,null);assertDoesNotThrow(()->ScenarioInputs.validate(selection(),p));
        assertNull(p.matureHeightM());assertNull(p.crownDiameterM());assertNull(p.assumedCostAed());
        assertDoesNotThrow(()->ScenarioInputs.validate(selection(),parameters(10d,0d,"2023-09-24T10:00:00+04:00","2026-12-06")));
    }
    @Test void rejectsNonfiniteNegativeZeroHeightsAndUnsupportedBounds() {
        for (double height:new double[]{Double.NaN,Double.POSITIVE_INFINITY,-1,0,201})
            assertThrows(DomainError.class,()->ScenarioInputs.validate(selection(),parameters(height,null,null,null)));
        assertThrows(DomainError.class,()->ScenarioInputs.validate(selection(),parameters(10d,1.1,null,null)));
    }
    @Test void timeRequiresOffsetAndSelectionIsExplicit() {
        assertThrows(DomainError.class,()->ScenarioInputs.validate(selection(),parameters(null,null,"2023-09-24T10:00:00",null)));
        assertThrows(DomainError.class,()->ScenarioInputs.validate(selection(),parameters(null,null,null,"2026-13-06")));
        assertThrows(DomainError.class,()->ScenarioInputs.validate(null,parameters(null,null,null,null)));
        assertThrows(DomainError.class,()->ScenarioInputs.validate(selection(),null));
    }
}

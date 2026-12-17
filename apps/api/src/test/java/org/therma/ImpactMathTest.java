package org.therma;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class ImpactMathTest {
    @Test void approvedSyntheticFixtureIsNegativeFourPointFiveKelvin() {
        assertEquals(-4.5,ImpactMath.difference(52d,48d,51.5,52d));
        assertEquals(-4.5,ImpactMath.difference(325.15,321.15,324.65,325.15),1e-10);
        assertEquals(0,ImpactMath.difference(0d,0d,0d,0d));
    }
    @Test void missingControlsRemainNullAndNonfiniteValuesFail() {
        assertNull(ImpactMath.difference(52d,48d,null,52d));assertNull(ImpactMath.difference(null,48d,51.5,52d));
        assertThrows(DomainError.class,()->ImpactMath.difference(Double.NaN,48d,51.5,52d));
    }
}

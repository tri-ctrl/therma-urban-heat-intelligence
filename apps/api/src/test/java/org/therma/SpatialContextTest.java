package org.therma;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class SpatialContextTest {
    @Test void metricBuffersAndBoundsFailClosed() {
        for (int m:new int[]{0,100,300,500}) assertDoesNotThrow(()->SpatialContextController.validate(m,"a".repeat(64),"",100));
        for (int m:new int[]{-1,1,101,501,1000}) assertThrows(DomainError.class,()->SpatialContextController.validate(m,"a".repeat(64),"",50));
        assertThrows(DomainError.class,()->SpatialContextController.validate(100,"bad","",50));
        assertThrows(DomainError.class,()->SpatialContextController.validate(100,"a".repeat(64),"a".repeat(36),50));
    }
}

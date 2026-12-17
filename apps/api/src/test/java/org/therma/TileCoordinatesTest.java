package org.therma;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class TileCoordinatesTest {
    @Test void boundedCoordinates() {
        for (int[] c:new int[][]{{-1,0,0},{19,0,0},{1,2,0},{1,0,2},{1,-1,0}})
            assertThrows(DomainError.class,()->TileController.coordinates(c[0],c[1],c[2]));
        assertDoesNotThrow(()->TileController.coordinates(18,262143,262143));
    }
}

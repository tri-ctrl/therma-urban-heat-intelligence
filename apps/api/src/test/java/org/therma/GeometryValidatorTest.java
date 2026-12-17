package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class GeometryValidatorTest {
    final ObjectMapper json = new ObjectMapper();
    @Test void acceptsClosedPolygonAndMultiPolygon() throws Exception {
        GeometryValidator.validate(json.readTree("{\"type\":\"Polygon\",\"coordinates\":[[[54,24],[54.1,24],[54.1,24.1],[54,24]]]}"));
        GeometryValidator.validate(json.readTree("{\"type\":\"MultiPolygon\",\"coordinates\":[[[[54,24],[54.1,24],[54.1,24.1],[54,24]]]]}"));
    }
    @Test void rejectsMalformedDimensionsRangeAndClosure() throws Exception {
        for (String geometry : new String[]{
            "null", "{\"type\":\"Point\",\"coordinates\":[54,24]}",
            "{\"type\":\"Polygon\",\"coordinates\":[[[54,24],[54,25],[55,25],[55,24]]]}",
            "{\"type\":\"Polygon\",\"coordinates\":[[[181,24],[54,25],[55,25],[181,24]]]}",
            "{\"type\":\"Polygon\",\"coordinates\":[[[54,24,0],[54,25],[55,25],[54,24,0]]]}",
            "{\"type\":\"MultiPolygon\",\"coordinates\":[]}"}) {
            var node = json.readTree(geometry);
            assertThrows(DomainError.class, () -> GeometryValidator.validate(node), geometry);
        }
    }
    @Test void enforcesTotalPositionBound() throws Exception {
        var geometry = json.createObjectNode().put("type", "Polygon");
        var polygon = geometry.putArray("coordinates");
        for (int r=0; r<2; r++) {
            var ring = polygon.addArray();
            for (int i=0; i<6000; i++) ring.addArray().add(54).add(24);
        }
        assertThrows(DomainError.class, () -> GeometryValidator.validate(geometry));
    }
}

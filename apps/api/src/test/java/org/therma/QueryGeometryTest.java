package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class QueryGeometryTest {
    final ObjectMapper mapper=new ObjectMapper();
    @Test void validatesBoundedAccessibleMeasurementGeometries() throws Exception {
        QueryGeometry.validate(mapper.readTree("{\"type\":\"Point\",\"coordinates\":[54.4,24.5]}"),300);
        QueryGeometry.validate(mapper.readTree("{\"type\":\"LineString\",\"coordinates\":[[54.4,24.5],[54.41,24.5]]}"),0);
        QueryGeometry.validate(mapper.readTree("{\"type\":\"Polygon\",\"coordinates\":[[[54.4,24.5],[54.41,24.5],[54.4,24.51],[54.4,24.5]]]}"),0);
    }
    @Test void rejectsMalformedCoordinatesUnsupportedRadiusAndComplexity() throws Exception {
        for(String g:new String[]{"null","{\"type\":\"Point\",\"coordinates\":[181,24]}","{\"type\":\"LineString\",\"coordinates\":[54,24]}","{\"type\":\"LineString\",\"coordinates\":[[54,24]]}","{\"type\":\"Polygon\",\"coordinates\":[[[54,24],[55,24],[55,25],[54,25]]]}"}) {
            var node=mapper.readTree(g);assertThrows(DomainError.class,()->QueryGeometry.validate(node,0));
        }
        var point=mapper.readTree("{\"type\":\"Point\",\"coordinates\":[54,24]}");assertThrows(DomainError.class,()->QueryGeometry.validate(point,250));
        var g=mapper.createObjectNode().put("type","LineString");var c=g.putArray("coordinates");for(int i=0;i<257;i++) c.addArray().add(54+i*.00001).add(24);
        assertThrows(DomainError.class,()->QueryGeometry.validate(g,0));
    }
}

package org.therma;

import com.fasterxml.jackson.databind.JsonNode;

final class GeometryValidator {
    static void validate(JsonNode geometry) {
        if (geometry == null || !geometry.isObject() || geometry.size() != 2 ||
            !geometry.has("type") || !geometry.has("coordinates")) fail();
        String type = geometry.path("type").asText();
        JsonNode coordinates = geometry.get("coordinates");
        int[] count = {0};
        if (type.equals("Polygon")) polygon(coordinates, count);
        else if (type.equals("MultiPolygon")) {
            array(coordinates, 1, 100);
            coordinates.forEach(p -> polygon(p, count));
        } else fail();
    }
    private static void polygon(JsonNode polygon, int[] count) {
        array(polygon, 1, 100);
        for (JsonNode ring : polygon) {
            array(ring, 4, 10000);
            for (int i = 0; i < ring.size(); i++) {
                JsonNode point = ring.get(i);
                array(point, 2, 2);
                if (!point.get(0).isNumber() || !point.get(1).isNumber()) fail();
                double x = point.get(0).asDouble(), y = point.get(1).asDouble();
                if (!Double.isFinite(x) || !Double.isFinite(y) || Math.abs(x) > 180 || Math.abs(y) > 90) fail();
                if (++count[0] > 10000) fail();
                if (i > 0 && Math.abs(x - ring.get(i - 1).get(0).asDouble()) > 180) fail();
            }
            JsonNode first = ring.get(0), last = ring.get(ring.size() - 1);
            if (first.get(0).asDouble() != last.get(0).asDouble() || first.get(1).asDouble() != last.get(1).asDouble()) fail();
        }
    }
    private static void array(JsonNode value, int min, int max) {
        if (value == null || !value.isArray() || value.size() < min || value.size() > max) fail();
    }
    private static void fail() { throw new DomainError(422, "Expected closed WGS84 Polygon or MultiPolygon; maximum 10000 positions, 100 rings or polygons, no antimeridian crossing"); }
}

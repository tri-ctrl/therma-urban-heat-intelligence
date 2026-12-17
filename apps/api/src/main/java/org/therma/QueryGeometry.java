package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.Set;

final class QueryGeometry {
    static void validate(JsonNode g,int radius) {
        if(g==null || !g.isObject() || g.size()!=2 || !Set.of("Point","LineString","Polygon").contains(g.path("type").asText())) fail();
        if(!Set.of(0,100,300,500).contains(radius) || (radius>0 && !g.path("type").asText().equals("Point"))) fail();
        int[] count={0};positions(g.path("coordinates"),count,0);
        if(count[0]==0 || count[0]>256) fail();
        if(g.path("type").asText().equals("Polygon")) GeometryValidator.validate(g);
        if(g.path("type").asText().equals("Point") && (g.path("coordinates").size()!=2 || !g.path("coordinates").get(0).isNumber())) fail();
        if(g.path("type").asText().equals("LineString") && (g.path("coordinates").size()<2 || !g.path("coordinates").get(0).isArray() || g.path("coordinates").get(0).size()!=2 || !g.path("coordinates").get(0).get(0).isNumber())) fail();
    }
    private static void positions(JsonNode p,int[] count,int depth) {
        if(!p.isArray() || p.isEmpty() || depth>2) fail();
        if(p.get(0).isNumber()) {
            if(p.size()!=2 || !p.get(1).isNumber() || !Double.isFinite(p.get(0).asDouble()) || !Double.isFinite(p.get(1).asDouble()) || Math.abs(p.get(0).asDouble())>180 || Math.abs(p.get(1).asDouble())>90 || ++count[0]>256) fail();
        } else for(var child:p) positions(child,count,depth+1);
    }
    private static void fail() {throw new DomainError(422,"Temporary query requires WGS84 Point, LineString or closed Polygon, at most256positions; point radius0/100/300/500m");}
}

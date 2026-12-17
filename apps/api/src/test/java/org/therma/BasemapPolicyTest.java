package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.Set;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class BasemapPolicyTest {
    final ObjectMapper mapper=new ObjectMapper();
    ObjectNode config() {
        return mapper.createObjectNode().put("id","licensed-local").put("name","Licensed local tiles").put("kind","RASTER_XYZ").put("category","street")
            .put("url","/basemaps/local/{z}/{x}/{y}.png").put("attribution","Local cartographer").put("license","Owner-provided local rights").put("rightsConfirmed",true);
    }
    @Test void acceptsLicensedLocalAndExplicitHttpsTemplates() {
        BasemapPolicy.validate(config(),Set.of());
        BasemapPolicy.validate(config().put("url","https://tiles.example.org/{z}/{x}/{y}.png"),Set.of("tiles.example.org"));
        BasemapPolicy.validate(config().put("kind","WMS").put("url","/basemaps/wms?service=WMS&request=GetMap&bbox={bbox-epsg-3857}&crs=EPSG:3857&width=256&height=256&layers=context&format=image/png"),Set.of());
    }
    @Test void rejectsSecretsUnsafeHostsTraversalAndMissingRights() {
        for(String url:new String[]{"https://unapproved.example/a", "http://tiles.example.org/a", "https://127.0.0.1/a", "https://localhost/a", "//tiles.example.org/a", "/basemaps/../api/a", "/basemaps/%2e%2e/api/a", "/basemaps/a?token=private", "https://user:pass@tiles.example.org/a", "file:///etc/passwd", "https://tiles.example.org/a#secret", "https://tiles.example.org:9443/a"})
            assertThrows(DomainError.class,()->BasemapPolicy.validate(config().put("url",url),Set.of("tiles.example.org","127.0.0.1","localhost")),url);
        assertThrows(DomainError.class,()->BasemapPolicy.validate(config().put("rightsConfirmed",false),Set.of()));
        assertThrows(DomainError.class,()->BasemapPolicy.validate(config().put("attribution","<script>unsafe</script>"),Set.of()));
    }
    @Test void rejectsNestedRemoteStyleDiscovery() throws Exception {
        var c=config().put("kind","STYLE");c.set("style",mapper.readTree("{\"version\":8,\"sources\":{\"remote\":{\"type\":\"vector\",\"url\":\"https://tiles.example.org/style.json\"}},\"layers\":[]}"));
        assertThrows(DomainError.class,()->BasemapPolicy.validate(c,Set.of("tiles.example.org")));
    }
}

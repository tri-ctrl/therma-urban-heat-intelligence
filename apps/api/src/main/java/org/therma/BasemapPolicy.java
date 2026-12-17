package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import java.net.URI;
import java.util.*;

/** Display URL policy. No backend network fetch, proxy, credentials or remote style discovery. */
final class BasemapPolicy {
    static final Set<String> KINDS=Set.of("BACKGROUND","RASTER_XYZ","VECTOR","STYLE","WMS","WMTS");
    static void validate(JsonNode c,Set<String> hosts) {
        if (c==null || !c.isObject() || c.toString().length()>65536) fail();
        c.fieldNames().forEachRemaining(k->{if (!Set.of("id","name","kind","category","url","attribution","license","rightsConfirmed","exportAllowed","sourceLayer","style","color","minZoom","maxZoom").contains(k)) fail();});
        if (!c.path("id").asText().matches("[a-z][a-z0-9-]{0,63}") || c.path("id").asText().startsWith("offline-") ||
            c.path("name").asText().isBlank() || c.path("name").asText().length()>120 || !KINDS.contains(c.path("kind").asText()) ||
            !Set.of("light","dark","street","imagery","context").contains(c.path("category").asText()) ||
            c.path("attribution").asText().isBlank() || c.path("attribution").asText().length()>500 ||
            c.path("attribution").asText().matches("(?s).*[<>].*") || c.path("license").asText().isBlank() ||
            c.path("license").asText().length()>500 || !c.path("rightsConfirmed").asBoolean(false)) fail();
        int min=c.path("minZoom").asInt(0),max=c.path("maxZoom").asInt(18);
        if (min<0 || max>22 || min>max) fail();
        String kind=c.path("kind").asText();
        if (kind.equals("BACKGROUND")) {if (!c.path("color").asText().matches("#[0-9a-fA-F]{6}")) fail();}
        else if (kind.equals("STYLE")) {
            var s=c.path("style");
            if (!s.isObject() || s.path("version").asInt()!=8 || !s.path("sources").isObject() || s.path("sources").size()>8 ||
                !s.path("layers").isArray() || s.path("layers").size()>64) fail();
            s.fieldNames().forEachRemaining(k->{if (!Set.of("version","sources","layers").contains(k)) fail();});
            s.path("sources").elements().forEachRemaining(source->{
                if (!Set.of("raster","vector").contains(source.path("type").asText()) || source.has("url") || source.has("data")) fail();
                if (!source.path("tiles").isArray() || source.path("tiles").isEmpty() || source.path("tiles").size()>4) fail();
                source.path("tiles").forEach(t->url(t.asText(),hosts));
                source.fieldNames().forEachRemaining(k->{if (!Set.of("type","tiles","tileSize","minzoom","maxzoom","bounds","attribution","scheme").contains(k)) fail();});
            });
            s.path("layers").forEach(layer->{
                if (!Set.of("background","fill","line","circle","raster").contains(layer.path("type").asText()) || layer.path("id").asText().isBlank()) fail();
                if (!layer.path("type").asText().equals("background") && !s.path("sources").has(layer.path("source").asText())) fail();
            });
        } else {
            url(c.path("url").asText(),hosts);
            if (kind.equals("VECTOR") && !c.path("sourceLayer").asText().matches("[A-Za-z0-9_-]{1,100}")) fail();
        }
    }
    static void url(String raw,Set<String> hosts) {
        if (raw.length()>2048 || raw.contains("\\") || raw.contains("..") || raw.matches("(?s).*[\\s\\p{Cntrl}].*")) fail();
        String clean=raw;
        for (String token:List.of("{z}","{x}","{y}","{bbox-epsg-3857}")) clean=clean.replace(token,"0");
        if (clean.contains("{") || clean.contains("}")) fail();
        URI u;try {u=URI.create(clean);}catch (Exception e) {throw new DomainError(422,"Invalid basemap URL");}
        if (u.getRawUserInfo()!=null || u.getFragment()!=null || clean.contains("%")) fail();
        if (raw.startsWith("/basemaps/") && u.getHost()==null && !raw.startsWith("//")) { /* Same-origin licensed local assets. */ }
        else {
            String host=u.getHost();
            if (!"https".equals(u.getScheme()) || host==null || !hosts.contains(host.toLowerCase(Locale.ROOT)) ||
                host.matches("[0-9.]+") || host.contains(":") || host.equals("localhost") || host.endsWith(".localhost") || host.endsWith(".local") || host.endsWith(".internal") ||
                (u.getPort()!=-1 && u.getPort()!=443)) fail();
        }
        if (u.getRawQuery()!=null) for (String pair:u.getRawQuery().split("&")) {
            String key=pair.split("=",2)[0].toLowerCase(Locale.ROOT);
            if (!Set.of("service","request","version","layers","styles","format","transparent","srs","crs","bbox","width","height","tilematrixset","tilematrix","tilerow","tilecol").contains(key)) fail();
        }
    }
    private static void fail() {throw new DomainError(422,"Use a bounded licensed basemap, safe same-origin /basemaps/ assets or explicitly allowlisted HTTPS tile host; no credentials or remote style URLs");}
}

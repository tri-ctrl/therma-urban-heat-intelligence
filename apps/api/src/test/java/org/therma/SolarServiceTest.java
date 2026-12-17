package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class SolarServiceTest {
    @Test void privateServiceRequestIsScopedBoundedAndRejectsInvalidResponsesWithoutLeakingSecrets() throws Exception {
        var mapper=new ObjectMapper();var response=new AtomicReference<>("""
            {"timeUtc":"2003-10-17T19:30:30Z","latitude":39.0,"longitude":-105.0,
             "elevationDegrees":40.0,"azimuthDegrees":194.0,"algorithmVersion":"1.0.0",
             "evidenceClass":"MODELLED","library":"pvlib 0.13.1","status":"AVAILABLE","assumptions":[]}
            """);
        var received=new AtomicReference<String>();var receivedToken=new AtomicReference<String>();
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/internal/solar/position",exchange->{
            received.set(new String(exchange.getRequestBody().readAllBytes(),StandardCharsets.UTF_8));
            receivedToken.set(exchange.getRequestHeaders().getFirst("X-Therma-Service-Token"));
            var bytes=response.get().getBytes(StandardCharsets.UTF_8);exchange.sendResponseHeaders(200,bytes.length);
            try(var out=exchange.getResponseBody()) {out.write(bytes);}
        });server.start();
        try {
            var service=new SolarService(mapper,"http://127.0.0.1:"+server.getAddress().getPort()+"/internal/catalog","SYNTHETIC-fixture-secret");
            assertEquals(194,service.position("2003-10-17T19:30:30Z",39,-105).path("azimuthDegrees").asInt());
            assertEquals("SYNTHETIC-fixture-secret",receivedToken.get());
            assertEquals(39,mapper.readTree(received.get()).path("latitude").asInt());
            response.set(response.get().replace("194.0","999.0"));
            assertThrows(DomainError.class,()->service.position("2003-10-17T19:30:30Z",39,-105));
            response.set(" ".repeat(16385));
            var ex=assertThrows(DomainError.class,()->service.position("2003-10-17T19:30:30Z",39,-105));
            assertFalse(ex.getMessage().contains("secret"));
        } finally {server.stop(0);}
    }
}

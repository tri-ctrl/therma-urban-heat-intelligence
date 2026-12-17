package org.therma;

import com.nimbusds.jose.*;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jose.jwk.*;
import com.nimbusds.jose.jwk.gen.RSAKeyGenerator;
import com.nimbusds.jwt.*;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.time.Instant;
import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.jwt.*;
import static org.junit.jupiter.api.Assertions.*;

class JwtVerificationTest {
    @Test void verifiesSignatureIssuerAudienceExpiryAndSubject() throws Exception {
        RSAKey key = new RSAKeyGenerator(2048).keyID("local-test").generate();
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/jwks", exchange -> {
            byte[] body = new JWKSet(key.toPublicJWK()).toString().getBytes(java.nio.charset.StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length); exchange.getResponseBody().write(body); exchange.close();
        });
        server.start();
        try {
            JwtDecoder decoder = new SecurityConfig().jwtDecoder("https://issuer.test", "http://127.0.0.1:" + server.getAddress().getPort() + "/jwks", "therma-api");
            assertEquals("user", decoder.decode(token(key, "https://issuer.test", "therma-api", "user", 300)).getSubject());
            for (String token : List.of(token(key, "https://wrong.test", "therma-api", "user", 300),
                token(key, "https://issuer.test", "other-api", "user", 300), token(key, "https://issuer.test", "therma-api", "user", -300),
                token(key, "https://issuer.test", "therma-api", null, 300), token(key, "https://issuer.test", "therma-api", "user", null),
                token(new RSAKeyGenerator(2048).keyID("local-test").generate(), "https://issuer.test", "therma-api", "user", 300)))
                assertThrows(JwtException.class, () -> decoder.decode(token));
        } finally { server.stop(0); }
    }
    private String token(RSAKey key, String issuer, String audience, String subject, Integer seconds) throws Exception {
        var claims = new JWTClaimsSet.Builder().issuer(issuer).audience(audience).subject(subject).issueTime(new Date());
        if (seconds != null) claims.expirationTime(Date.from(Instant.now().plusSeconds(seconds)));
        SignedJWT signed = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.RS256).keyID(key.getKeyID()).build(), claims.build());
        signed.sign(new RSASSASigner(key)); return signed.serialize();
    }
}

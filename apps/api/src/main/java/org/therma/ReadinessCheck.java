package org.therma;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/** HTTP readiness probe executed inside the JRE image without shell TCP checks. */
public final class ReadinessCheck {
    public static void main(String[] args) throws Exception {
        var client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:8080/actuator/health/readiness"))
                .timeout(Duration.ofSeconds(6)).GET().build();
        if (client.send(request, HttpResponse.BodyHandlers.discarding()).statusCode() != 200) {
            System.exit(1);
        }
    }
}

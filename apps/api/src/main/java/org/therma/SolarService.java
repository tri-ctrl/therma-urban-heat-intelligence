package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/** Private geometric calculation; never accepts client scientific attestations. */
@Component
class SolarService {
    private final String endpoint,token;
    private final ObjectMapper mapper;
    private final HttpClient http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).followRedirects(HttpClient.Redirect.NEVER).build();
    SolarService(ObjectMapper mapper,@Value("${therma.catalog.url}") String endpoint,@Value("${therma.catalog.token}") String token) {
        this.mapper=mapper;this.endpoint=endpoint.replace("/internal/catalog","/internal/solar/position");this.token=token;
    }
    JsonNode position(String time,double latitude,double longitude) {
        if (token.isBlank()) throw new DomainError(503,"Solar service authentication unavailable");
        try {
            var body=mapper.writeValueAsBytes(Map.of("timeUtc",time,"latitude",latitude,"longitude",longitude));
            var request=HttpRequest.newBuilder(URI.create(endpoint)).timeout(Duration.ofSeconds(10))
                .header("X-Therma-Service-Token",token).header("Content-Type","application/json")
                .POST(HttpRequest.BodyPublishers.ofByteArray(body)).build();
            var response=http.send(request,HttpResponse.BodyHandlers.ofInputStream());
            byte[] bytes;try (var input=response.body()) {bytes=input.readNBytes(16385);}
            if (response.statusCode()==422) throw new DomainError(422,"Solar calculation requires a supported offset-qualified time within1900–2100");
            if (response.statusCode()!=200 || bytes.length>16384) throw new DomainError(503,"Solar calculation unavailable; retry");
            var result=mapper.readTree(bytes);
            if (!result.path("elevationDegrees").isNumber() || !result.path("azimuthDegrees").isNumber()
                || !Double.isFinite(result.path("elevationDegrees").asDouble()) || !Double.isFinite(result.path("azimuthDegrees").asDouble())
                || Math.abs(result.path("elevationDegrees").asDouble())>90 || result.path("azimuthDegrees").asDouble()<0 || result.path("azimuthDegrees").asDouble()>=360
                || result.path("latitude").asDouble(Double.NaN)!=latitude || result.path("longitude").asDouble(Double.NaN)!=longitude
                || !java.time.Instant.parse(result.path("timeUtc").asText()).equals(java.time.OffsetDateTime.parse(time).toInstant())
                || !result.path("algorithmVersion").asText().equals("1.0.0") || !result.path("evidenceClass").asText().equals("MODELLED")
                || !result.path("library").asText().equals("pvlib 0.13.1") || !result.path("assumptions").isArray()
                || !java.util.List.of("AVAILABLE","LOW_SUN","NIGHT").contains(result.path("status").asText())) throw new DomainError(503,"Solar response failed input checks");
            return result;
        } catch (DomainError ex) {throw ex;}
        catch (InterruptedException ex) {Thread.currentThread().interrupt();throw new DomainError(503,"Solar calculation interrupted");}
        catch (Exception ex) {throw new DomainError(503,"Solar calculation unavailable; retry");}
    }
    JsonNode shadows(Map<String,Object> body) {
        if(token.isBlank()) throw new DomainError(503,"Shadow service authentication unavailable");
        try {
            byte[] input=mapper.writeValueAsBytes(body);
            if(input.length>8388608) throw new DomainError(422,"UNSUPPORTED: retained geometry exceeds8MiB; no truncation");
            var request=HttpRequest.newBuilder(URI.create(endpoint.replace("/position","/shadows"))).timeout(Duration.ofSeconds(45))
                .header("X-Therma-Service-Token",token).header("Content-Type","application/json")
                .POST(HttpRequest.BodyPublishers.ofByteArray(input)).build();
            var response=http.send(request,HttpResponse.BodyHandlers.ofInputStream());
            byte[] bytes;try(var stream=response.body()) {bytes=stream.readNBytes(16777217);}
            if(response.statusCode()==422) throw new DomainError(422,"Shadow calculation requires valid explicit quarter-hour civil time, timezone and supported geometry");
            if(response.statusCode()==429) throw new DomainError(429,"Shadow calculation capacity busy; retry");
            if(response.statusCode()!=200 || bytes.length>16777216) throw new DomainError(503,"Shadow calculation unavailable or response exceeds supported size; retry");
            var result=mapper.readTree(bytes);
            if(!java.util.Set.of("PARTIAL","UNSUPPORTED").contains(result.path("status").asText())
                || !result.path("classification").asText().equals("MODELLED")
                || result.path("status").asText().equals("PARTIAL") && (!result.path("algorithm").path("version").asText().equals("1.0.0")
                  || !result.path("simulation").path("date").asText().equals(body.get("date"))
                  || !result.path("simulation").path("localTime").asText().equals(body.get("localTime"))
                  || !result.path("simulation").path("timezone").asText().equals(body.get("timezone"))))
                throw new DomainError(503,"Shadow response failed input checks");
            return result;
        } catch(DomainError ex) {throw ex;}
        catch(InterruptedException ex) {Thread.currentThread().interrupt();throw new DomainError(503,"Shadow calculation interrupted");}
        catch(Exception ex) {
            org.slf4j.LoggerFactory.getLogger(SolarService.class).warn("Shadow service response failed ({})", ex.getClass().getSimpleName());
            throw new DomainError(503,"Shadow calculation unavailable; retry");
        }
    }

}

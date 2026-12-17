package org.therma;
import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
final class ReportDocument {
    static ObjectNode envelope(ObjectMapper mapper,JsonNode content) {
        try {
            String json=mapper.writeValueAsString(content);byte[] bytes=json.getBytes(StandardCharsets.UTF_8);
            if(bytes.length>5_000_000)throw new DomainError(422,"Research export exceeds5MB; select fewer proposal versions");
            var result=mapper.createObjectNode();result.put("schemaVersion","1.0.0").put("dataMode","REAL").put("exportClass","RESEARCH_ONLY")
                .put("label","EXPLORATORY RESEARCH EXPORT · NOT INDEPENDENTLY VALIDATED · OPERATIONAL USE DISABLED")
                .put("contentJson",json).put("contentBytes",bytes.length).put("contentSha256",HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)));
            result.set("product",content.path("profile").path("product").deepCopy());return result;
        }catch(DomainError ex){throw ex;}catch(Exception ex){throw new IllegalStateException("Research export serialization failed",ex);}
    }
}

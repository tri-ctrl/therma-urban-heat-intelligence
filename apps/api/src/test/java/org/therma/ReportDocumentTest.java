package org.therma;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class ReportDocumentTest {
    @Test void exactUtf8ContentHashPreservesNullsLabelsAndDeterminism() throws Exception {
        var m=new ObjectMapper();var content=m.readTree("{\"profile\":{\"product\":{\"state\":\"EXPLORATORY\"}},\"missing\":null,\"reason\":\"SYNTHETIC export fixture\"}");
        var r=ReportDocument.envelope(m,content);assertEquals(r,ReportDocument.envelope(m,content));
        var bytes=r.path("contentJson").asText().getBytes(StandardCharsets.UTF_8);
        assertEquals(bytes.length,r.path("contentBytes").asInt());assertEquals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)),r.path("contentSha256").asText());
        assertTrue(m.readTree(bytes).path("missing").isNull());assertEquals("RESEARCH_ONLY",r.path("exportClass").asText());
    }
}

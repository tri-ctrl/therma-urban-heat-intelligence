package org.therma;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class ValidationControllerTest {
    @Test void technicalMetadataCannotBecomeIndependentValidationOrFabricateReferenceStatistics() throws Exception {
        var mapper=new ObjectMapper();var profile=mapper.readTree("{\"dataMode\":\"SYNTHETIC\",\"product\":{\"provenance\":[{\"fixture\":true}],\"untrustedLabel\":\"VALIDATED\"}}");
        var result=ValidationController.summarize(mapper,profile);
        assertEquals("NOT_PERFORMED",result.path("independentValidation").asText());assertFalse(result.path("restrictedReleaseAllowed").asBoolean());
        for(String key:new String[]{"matchedSampleSize","biasK","maeK","rmseK"})assertTrue(result.path("independentReference").path(key).isNull());
        assertEquals(profile,result.path("sourceProfile"));assertEquals(4,result.path("unmetGates").size());
    }
}

package org.therma;

import static org.junit.jupiter.api.Assertions.*;
import com.fasterxml.jackson.databind.*;
import java.util.*;
import org.junit.jupiter.api.Test;

class ShadowSimulationTest {
    ShadowSimulationController.Query query(String date,String time,String zone,String purpose,JsonNode geometry,UUID object,int buffer) {
        return new ShadowSimulationController.Query(UUID.randomUUID(),UUID.randomUUID(),UUID.randomUUID(),geometry,object,buffer,date,time,zone,purpose,false,false);
    }
    @Test void explicitTimezoneQuarterHourAndUnambiguousCivilTimeRequired() {
        assertDoesNotThrow(()->ShadowSimulationController.validate(query("2026-06-21","12:00","Asia/Dubai","RESEARCH",null,null,0)));
        for(var values:List.of(List.of("2026-02-30","12:00","Asia/Dubai"),List.of("2026-06-21","12:01","Asia/Dubai"),List.of("2026-11-01","01:30","America/New_York"),List.of("2026-03-08","02:30","America/New_York"),List.of("2026-01-01","12:00","Invalid/Zone")))
            assertThrows(DomainError.class,()->ShadowSimulationController.validate(query(values.get(0),values.get(1),values.get(2),"RESEARCH",null,null,0)));
    }
    @Test void scopedSupportsAndReleaseDenial() throws Exception {
        for(String p:List.of("RESEARCH_EXPORT","SCIENTIFIC_RELEASE","OPERATIONAL_RELEASE","")) assertThrows(DomainError.class,()->ShadowSimulationController.validate(query("2026-06-21","12:00","Asia/Dubai",p,null,null,0)));
        var g=new ObjectMapper().readTree("{\"type\":\"Polygon\",\"coordinates\":[[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.4]]]}");
        assertDoesNotThrow(()->ShadowSimulationController.validate(query("2026-06-21","12:00","Asia/Dubai","RESEARCH",g,null,0)));
        assertThrows(DomainError.class,()->ShadowSimulationController.validate(query("2026-06-21","12:00","Asia/Dubai","RESEARCH",g,UUID.randomUUID(),0)));
        assertThrows(DomainError.class,()->ShadowSimulationController.validate(query("2026-06-21","12:00","Asia/Dubai","RESEARCH",null,UUID.randomUUID(),200)));
        assertThrows(DomainError.class,()->ShadowSimulationController.validate(null));
    }
}

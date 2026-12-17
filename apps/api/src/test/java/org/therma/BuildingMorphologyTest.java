package org.therma;

import static org.junit.jupiter.api.Assertions.*;
import com.fasterxml.jackson.databind.*;
import java.util.*;
import org.junit.jupiter.api.Test;

class BuildingMorphologyTest {
    private BuildingMorphologyController.Query query(JsonNode geometry,UUID object,String component,int buffer,String purpose) {
        return new BuildingMorphologyController.Query(UUID.randomUUID(),UUID.randomUUID(),UUID.randomUUID(),geometry,object,component==null?null:UUID.randomUUID(),component,buffer,null,null,null,purpose);
    }
    @Test void requiresOneValidBoundedSupportAndExistingBufferSizes() throws Exception {
        var polygon=new ObjectMapper().readTree("{\"type\":\"Polygon\",\"coordinates\":[[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.4]]]}");
        assertDoesNotThrow(()->BuildingMorphologyController.validate(query(polygon,null,null,0,"RESEARCH")));
        for(int radius:List.of(0,100,300,500)) assertDoesNotThrow(()->BuildingMorphologyController.validate(query(null,UUID.randomUUID(),null,radius,"RESEARCH")));
        assertDoesNotThrow(()->BuildingMorphologyController.validate(query(null,null,"retained-component",100,"RESEARCH")));
        assertThrows(DomainError.class,()->BuildingMorphologyController.validate(query(polygon,UUID.randomUUID(),null,0,"RESEARCH")));
        assertThrows(DomainError.class,()->BuildingMorphologyController.validate(query(null,null,"",100,"RESEARCH")));
        assertThrows(DomainError.class,()->BuildingMorphologyController.validate(query(null,null,null,200,"RESEARCH")));
        var point=new ObjectMapper().readTree("{\"type\":\"Point\",\"coordinates\":[54.4,24.4]}");
        assertThrows(DomainError.class,()->BuildingMorphologyController.validate(query(point,null,null,0,"RESEARCH")));
    }
    @Test void engineeringPermissionDoesNotAuthorizeReleaseOrRedistribution() {
        for(String purpose:List.of("RESEARCH_EXPORT","SCIENTIFIC_RELEASE","OPERATIONAL_RELEASE",""))
            assertThrows(DomainError.class,()->BuildingMorphologyController.validate(query(null,null,null,0,purpose)));
        assertThrows(DomainError.class,()->BuildingMorphologyController.validate(null));
    }
}

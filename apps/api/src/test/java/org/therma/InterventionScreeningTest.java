package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.therma.InterventionScreeningController.*;

class InterventionScreeningTest {
    private final UUID project=UUID.randomUUID(), aoi=UUID.randomUUID(), catalogue=UUID.randomUUID();
    private final ObjectMapper json=new ObjectMapper();

    @Test void requiresBoundedPolygonOrScopedSegment() throws Exception {
        JsonNode polygon=json.readTree("""
            {"type":"Polygon","coordinates":[[[54,24],[54.01,24],[54,24.01],[54,24]]]}
            """);
        assertDoesNotThrow(() -> validate(new Request(project,aoi,null,Type.SHADE_STRUCTURE,polygon,null,"RESEARCH")));
        assertDoesNotThrow(() -> validate(new Request(project,aoi,catalogue,Type.COOL_SURFACE,null,new Origin(UUID.randomUUID(),3d),"RESEARCH")));
        assertThrows(DomainError.class,() -> validate(new Request(project,aoi,null,Type.TREE_PLANTING,null,new Origin(UUID.randomUUID(),3d),"RESEARCH")));
        assertThrows(DomainError.class,() -> validate(new Request(project,aoi,catalogue,Type.TREE_PLANTING,null,new Origin(UUID.randomUUID(),31d),"RESEARCH")));
        assertThrows(DomainError.class,() -> validate(new Request(project,aoi,null,Type.SHADE_STRUCTURE,polygon,null,"RESEARCH_EXPORT")));
        assertThrows(DomainError.class,() -> validate(new Request(project,aoi,null,Type.SHADE_STRUCTURE,json.readTree("""
            {"type":"LineString","coordinates":[[54,24],[54,24.01]]}
            """),null,"RESEARCH")));
    }

    @Test void interventionPolicySeparatesConflictsFromMappedContext() {
        assertFalse(evaluates(Type.SHADE_STRUCTURE,"VEGETATION"));
        assertTrue(evaluates(Type.TREE_PLANTING,"VEGETATION"));
        assertTrue(evaluates(Type.COOL_SURFACE,"VEGETATION"));
        assertFalse(evaluates(Type.COOL_SURFACE,"TRANSPORT"));
        assertTrue(evaluates(Type.SHADE_STRUCTURE,"TRANSPORT"));
        assertTrue(evaluates(Type.COOL_SURFACE,"WATER"));
        assertEquals("CONFLICT_DETECTED",outcome(true,true,10,2));
        assertEquals("NO_CONFLICT_DETECTED",outcome(true,true,10,0));
        assertEquals("INSUFFICIENT_EVIDENCE",outcome(true,true,0,0));
        assertEquals("INSUFFICIENT_EVIDENCE",outcome(true,false,10,0));
        assertEquals("NOT_EVALUATED",outcome(false,true,10,2));
    }
}

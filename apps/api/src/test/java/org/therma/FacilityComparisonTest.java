package org.therma;
import static org.junit.jupiter.api.Assertions.*;
import java.util.*;
import org.junit.jupiter.api.Test;

class FacilityComparisonTest {
    private FacilityComparisonController.Query query(List<UUID> ids,int radius,String purpose) {
        return new FacilityComparisonController.Query(UUID.randomUUID(),UUID.randomUUID(),UUID.randomUUID(),ids,null,null,null,radius,purpose);
    }
    @Test void comparisonRequiresBoundedDistinctStableIdentitiesAndOneSharedBuffer() {
        var ids=List.of(UUID.randomUUID(),UUID.randomUUID(),UUID.randomUUID(),UUID.randomUUID(),UUID.randomUUID());
        for(int radius:List.of(100,300,500)) assertDoesNotThrow(()->FacilityComparisonController.validate(query(ids,radius,"RESEARCH")));
        assertThrows(DomainError.class,()->FacilityComparisonController.validate(query(List.of(),100,"RESEARCH")));
        assertThrows(DomainError.class,()->FacilityComparisonController.validate(query(List.of(ids.getFirst(),ids.getFirst()),100,"RESEARCH")));
        var six=new ArrayList<>(ids);six.add(UUID.randomUUID());assertThrows(DomainError.class,()->FacilityComparisonController.validate(query(six,100,"RESEARCH")));
        assertThrows(DomainError.class,()->FacilityComparisonController.validate(query(Arrays.asList(ids.getFirst(),null),100,"RESEARCH")));
        assertThrows(DomainError.class,()->FacilityComparisonController.validate(query(ids,0,"RESEARCH")));
        assertThrows(DomainError.class,()->FacilityComparisonController.validate(query(ids,200,"RESEARCH")));
    }
    @Test void comparisonCannotAuthorizePopulationExportOrScientificRelease() {
        for(String purpose:List.of("RESEARCH_EXPORT","SCIENTIFIC_RELEASE","OPERATIONAL_RELEASE"))
            assertThrows(DomainError.class,()->FacilityComparisonController.validate(query(List.of(UUID.randomUUID()),300,purpose)));
    }
    @Test void geographicDiscoveryRejectsInvalidOrUnboundedCoordinates() {
        assertArrayEquals(new double[]{54.4,24.4,54.5,24.5},GisController.bounds("54.4,24.4,54.5,24.5"));
        for(String b:List.of("NaN,24,55,25","54,24,Infinity,25","55,24,54,25","54,25,55,24","-181,24,55,25","54,24,55,90","54,24,55")) assertThrows(DomainError.class,()->GisController.bounds(b));
    }
}

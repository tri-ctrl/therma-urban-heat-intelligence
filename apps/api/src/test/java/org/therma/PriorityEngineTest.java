package org.therma;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class PriorityEngineTest {
    private final ObjectMapper mapper=new ObjectMapper();
    private final PriorityEngine.Weights defaults=new PriorityEngine.Weights(.4,.35,.25);
    @Test void syntheticWeightsChangeRanksAndTiesAreDeterministicAcrossInputOrder() {
        var a=new PriorityEngine.Candidate("a",1d,0d,0d);var b=new PriorityEngine.Candidate("b",0d,1d,1d);
        var r=PriorityEngine.evaluate(mapper,List.of(a,b),defaults);
        assertEquals("b",r.path("candidates").get(0).path("id").asText());
        assertEquals(1,r.path("candidates").get(0).path("minimumRank").asInt());assertEquals(2,r.path("candidates").get(0).path("maximumRank").asInt());
        assertEquals(r,PriorityEngine.evaluate(mapper,List.of(b,a),defaults));
        var tie=new PriorityEngine.Candidate("c",1d,0d,0d);
        assertEquals("a",PriorityEngine.evaluate(mapper,List.of(tie,a),defaults).path("candidates").get(0).path("id").asText());
    }
    @Test void missingMandatoryMetricsStayUnrankedEvenAtZeroWeightAndZeroIsValid() {
        var r=PriorityEngine.evaluate(mapper,List.of(new PriorityEngine.Candidate("a",1d,null,1d)),new PriorityEngine.Weights(1d,0d,0d));
        assertTrue(r.path("candidates").get(0).path("score").isNull());assertTrue(r.path("candidates").get(0).path("rank").isNull());
        assertEquals("EXPOSURE_UNAVAILABLE",r.path("candidates").get(0).path("missingInputs").get(0).asText());
        assertEquals(0,PriorityEngine.evaluate(mapper,List.of(new PriorityEngine.Candidate("z",0d,0d,0d)),defaults).path("candidates").get(0).path("score").asDouble());
    }
    @Test void rejectsInvalidWeightsBoundsAndDuplicateIdentity() {
        for(var w:List.of(new PriorityEngine.Weights(.5,.5,.5),new PriorityEngine.Weights(-1d,1d,1d),new PriorityEngine.Weights(Double.NaN,0d,1d)))assertThrows(DomainError.class,()->PriorityEngine.validate(w));
        assertThrows(DomainError.class,()->PriorityEngine.evaluate(mapper,List.of(new PriorityEngine.Candidate("a",1.1,0d,0d)),defaults));
        var a=new PriorityEngine.Candidate("a",0d,0d,0d);assertThrows(DomainError.class,()->PriorityEngine.evaluate(mapper,List.of(a,a),defaults));
    }
}

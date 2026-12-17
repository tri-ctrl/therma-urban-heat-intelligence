package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.math.*;
import java.util.*;

/** ALG0131.0.0, transparent proposal costs; no procurement or feasibility claim. */
final class ScenarioComparison {
    static ObjectNode cost(ObjectMapper mapper,JsonNode p) {
        var result=mapper.createObjectNode();var missing=result.putArray("missingInputs");
        for (String key:List.of("costQuantity","unitCostAed","costUnit","costDate","costSource"))
            if (!p.hasNonNull(key)) missing.add(key.toUpperCase(Locale.ROOT)+"_UNAVAILABLE");
        result.put("currency","AED").put("evidenceClass","MODELLED").put("assumptionStatus","USER_ASSUMED")
            .put("algorithmVersion","1.0.0");
        result.set("assumptions",p.deepCopy());
        if (missing.isEmpty()) {
            for (String key:List.of("costQuantity","unitCostAed"))
                if (!p.path(key).isNumber() || !Double.isFinite(p.path(key).asDouble()) || p.path(key).asDouble()<0)
                    throw new DomainError(422,"Finite nonnegative cost assumptions required");
            result.put("value",p.path("costQuantity").decimalValue().multiply(p.path("unitCostAed").decimalValue()).setScale(2,RoundingMode.HALF_UP));
            result.putNull("nullReason");
        } else result.putNull("value").put("nullReason","COMPLETE_QUANTITY_UNIT_PRICE_DATE_SOURCE_REQUIRED");
        result.put("limitation","Quantity × unit price in AED, rounded to0.01; user assumptions are not quotes or verified lifecycle costs. Legacy total is retained but not substituted.");
        return result;
    }
}

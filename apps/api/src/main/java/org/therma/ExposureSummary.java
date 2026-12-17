package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.List;

/** Separate facility indicators and residential proxy availability; no occupancy inference. */
final class ExposureSummary {
    private ExposureSummary() {}
    static ObjectNode summarize(JsonNode profile) {
        if (!profile.path("product").isObject() || !profile.path("componentId").isTextual())
            throw new DomainError(422,"Scoped selected-hotspot profile evidence required");
        var result=new ObjectMapper().createObjectNode();
        result.putObject("algorithm").put("id","EXPOSURE_SUMMARY").put("version","1.0.0");
        result.put("componentId",profile.path("componentId").asText()).put("publicationStatus","RESEARCH_ONLY");
        result.set("product",profile.path("product").deepCopy());
        result.set("sourceProfile",profile.deepCopy());
        var context=profile.path("context");
        boolean available=context.path("categories").isArray() && context.path("objectCount").isIntegralNumber();
        var facilities=result.putArray("facilityIndicators");
        for (String name:List.of("SCHOOL","HOSPITAL","BUS_STOP","PEDESTRIAN_PATH")) {
            var indicator=facilities.addObject();
            indicator.put("category",name).put("evidenceClass","OBSERVED")
                .put("label","Mapped source records; not people or occupancy");
            if (available) {
                long count=0;double length=0;
                for (JsonNode row:context.path("categories")) if (row.path("category").asText().equals(name)) {
                    count=row.path("objectCount").asLong();length=row.path("unionLengthM").asDouble();
                }
                indicator.put("mappedObjectCount",count).putNull("nullReason");
                if (name.equals("PEDESTRIAN_PATH")) indicator.put("unionLengthM",length);
                else indicator.putNull("unionLengthM");
            } else indicator.putNull("mappedObjectCount").putNull("unionLengthM").put("nullReason","MAPPED_CONTEXT_UNAVAILABLE");
        }
        var population=result.putObject("residentialPopulationProxy");
        population.put("evidenceClass","MODELLED").put("status","UNAVAILABLE").putNull("value")
            .put("unit","persons").put("nullReason","LICENSED_DATED_POPULATION_COUNT_GRID_UNAVAILABLE")
            .put("label","Residential population proxy; not actual occupancy");
        result.putObject("occupancy").putNull("value").put("nullReason","TIME_SPECIFIC_OCCUPANCY_UNAVAILABLE");
        result.putObject("personHours").putNull("value").put("nullReason","TIME_SPECIFIC_COUNTS_AND_APPROVED_HEAT_THRESHOLD_UNAVAILABLE");
        result.set("contextEvidence",context.deepCopy());
        result.putArray("limitations").add("OSM completeness unknown; mapped zero is not confirmed absence")
            .add("2026 mapped facilities are not contemporaneous with 2023 thermal observations")
            .add("Indicators cover only retained AOI support; categories can overlap and must not be added as people")
            .add("No population estimate, actual occupancy, person-hours or personal heat-risk inference is available");
        return result;
    }
}

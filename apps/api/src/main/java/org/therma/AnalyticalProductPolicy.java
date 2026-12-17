package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.*;

/** Scientific maturity is separate from measurement type and software verification. */
final class AnalyticalProductPolicy {
    enum State { UNAVAILABLE, EXPLORATORY, SCIENTIFICALLY_REVIEWED, INDEPENDENTLY_VALIDATED }
    record Source(UUID runId, String manifestSha256, JsonNode manifest) {}
    record Product(State state, String reviewStatus, String independentValidation,
                   boolean operationalUse, List<String> limitations, List<Map<String,Object>> provenance) {}
    private AnalyticalProductPolicy() {}

    static Product derive(List<Source> sources) { return derive(sources,List.of()); }

    static Product derive(List<Source> sources,List<String> inheritedLimitations) {
        if (sources.isEmpty()) return new Product(State.UNAVAILABLE,"PENDING","NOT_PERFORMED",false,
            List.of("Required published inputs are unavailable"),List.of());
        var limitations = new TreeSet<String>(inheritedLimitations);
        var lineage = new ArrayList<Map<String,Object>>();
        for (Source source:sources) {
            if (source.runId()==null || source.manifestSha256()==null || !source.manifestSha256().matches("[0-9a-f]{64}") || !source.manifest().path("result").path("summary").isObject())
                throw new DomainError(422,"Immutable published source evidence is required");
            JsonNode summary=source.manifest().path("result").path("summary");
            // No approved attestation registry exists yet. Manifest labels alone cannot promote maturity.
            limitations.add("Scientific review PENDING; independent validation NOT_PERFORMED; operational use disabled");
            for (String key:List.of("warnings","limitations")) {
                JsonNode values=summary.path(key);
                if (values.isArray()) for (JsonNode value:values) limitations.add(value.asText());
                else if (values.isTextual()) limitations.add(values.asText());
            }
            for (String key:List.of("publicationStatus","referenceKind","comparabilityStatus","weatherComparability",
                    "matchedReferenceStatus","historicalAlignment","completeness","independentValidation","reviewStatus"))
                if (summary.has(key)) limitations.add(key+": "+summary.get(key).toString());
            lineage.add(Map.of("runId",source.runId(),"manifestSha256",source.manifestSha256(),
                "algorithm",source.manifest().path("algorithm").deepCopy(),"sourceSummary",summary.deepCopy()));
        }
        return new Product(State.EXPLORATORY,"PENDING","NOT_PERFORMED",false,List.copyOf(limitations),List.copyOf(lineage));
    }

    static void requirePurpose(Product product, String purpose) {
        if (!List.of("RESEARCH","RESEARCH_EXPORT","SCIENTIFIC_RELEASE","OPERATIONAL_RELEASE").contains(purpose))
            throw new DomainError(400,"Unknown analytical use purpose");
        if (product.state()==State.UNAVAILABLE) throw new DomainError(422,"Required analytical inputs unavailable");
        if (!List.of("RESEARCH","RESEARCH_EXPORT").contains(purpose))
            throw new DomainError(409,"Restricted release unavailable: scientific comparability, qualified review, independent validation and release approval are required");
    }
}

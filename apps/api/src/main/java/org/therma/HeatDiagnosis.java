package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;

/** Research diagnosis from a server-built profile; associations never imply causes. */
final class HeatDiagnosis {
    private HeatDiagnosis() {}
    static ObjectNode evidenceSummary(JsonNode profile) {
        if (!profile.path("product").isObject() || !profile.path("componentId").isTextual())
            throw new DomainError(422,"A scoped selected-hotspot profile with provenance is required");
        ObjectNode result=new ObjectMapper().createObjectNode();
        result.putObject("algorithm").put("id","HEAT_DIAGNOSIS").put("version","1.0.0");
        result.put("publicationStatus","RESEARCH_ONLY").put("componentId",profile.path("componentId").asText())
            .put("causalInferenceEnabled",false);
        // The backend integration must provide its trusted profile, never accept client maturity/approval.
        result.set("product",profile.path("product").deepCopy());
        result.set("sourceProfile",profile.deepCopy());
        var findings=result.putArray("findings");
        for (String key:new String[]{"thermal","vegetation"}) {
            JsonNode metric=profile.path(key);
            var finding=findings.addObject();finding.put("kind",key).put("evidenceClass","OBSERVED");
            if (metric.path("areaWeightedMean").isNumber()) {
                finding.put("status","DESCRIPTIVE_ONLY").set("value",metric.path("areaWeightedMean").deepCopy());
                finding.putNull("nullReason");
            } else {
                finding.put("status","UNAVAILABLE").putNull("value");
                finding.put("nullReason",metric.path("nullReason").isTextual()?metric.path("nullReason").asText():"SOURCE_METRIC_UNAVAILABLE");
            }
            finding.set("sourceEvidence",metric.deepCopy());
        }
        var context=profile.path("context");
        var mapped=result.putObject("mappedContextAssociation");
        mapped.put("evidenceClass","ASSOCIATED").put("method","SPATIAL_COOCCURRENCE")
            .put("interpretation","Mapped objects intersect the selected hotspot context; this does not identify thermal drivers, occupancy or cooling");
        if (context.path("objectCount").isIntegralNumber() && context.path("objectCount").asLong()>=0) {
            mapped.put("status","DESCRIPTIVE_ONLY").put("mappedObjectCount",context.path("objectCount").asLong()).putNull("nullReason");
        } else {
            mapped.put("status","UNAVAILABLE").putNull("mappedObjectCount").put("nullReason","MAPPED_CONTEXT_UNAVAILABLE");
        }
        mapped.set("sourceEvidence",context.deepCopy());
        mapped.put("sourceCompleteness","UNKNOWN").put("historicalAlignment",false);
        var association=result.putObject("vegetationHeatAssociation");
        association.put("evidenceClass","ASSOCIATED").put("status","UNAVAILABLE").putNull("coefficient");
        association.put("nullReason",profile.path("pairedInferenceEnabled").asBoolean(false)
            ?"REVIEWED_PAIRED_SAMPLE_AND_METHOD_UNAVAILABLE":"PAIRED_INFERENCE_DISABLED");
        association.put("limitation","Separate descriptive metrics do not establish a driver association or causal effect");
        var model=result.putObject("predictiveModel");
        model.put("status","UNAVAILABLE").put("nullReason","SUITABLE_SPATIOTEMPORAL_TRAINING_AND_HELD_OUT_EVIDENCE_UNAVAILABLE")
            .put("limitation","No fitted driver model, feature importance or held-out improvement is established");
        for (String name:new String[]{"maeC","rmseC","biasC","medianBaselineMaeC"}) model.putNull(name);
        result.putArray("missingEvidence")
            .add("Weather comparability NOT_ESTABLISHED; no approved acquisition grouping")
            .add("Contemporary stable land cover and suitable canopy evidence unavailable")
            .add("Separate optical and thermal dates cannot establish a paired vegetation/heat relationship")
            .add("Appropriate training and spatial/date holdout evidence required before predictive driver modelling");
        return result;
    }
}

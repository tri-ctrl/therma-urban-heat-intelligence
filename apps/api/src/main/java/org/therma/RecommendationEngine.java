package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.security.MessageDigest;
import java.util.*;

/** ALG-009 1.0.0 screens mapped objects, never certifies feasibility or cooling. */
final class RecommendationEngine {
    private static final ObjectMapper MAPPER = new ObjectMapper();
    private final JsonNode config;
    private final String sha256;

    RecommendationEngine() {
        try (var stream=RecommendationEngine.class.getResourceAsStream("/recommendation-rules-v1.json")) {
            if (stream==null) throw new IllegalStateException("Screening rules unavailable");
            byte[] bytes=stream.readNBytes(65537);
            if (bytes.length>65536) throw new IllegalStateException("Screening rules exceed size limit");
            config=MAPPER.readTree(bytes);
            sha256=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
            if (!config.path("version").asText().equals("1.0.0") || !config.path("rules").isArray()
                || config.path("rules").isEmpty() || config.path("rules").size()>20)
                throw new IllegalStateException("Invalid versioned screening configuration");
        } catch (Exception ex) { throw new IllegalStateException("Cannot load versioned screening rules",ex); }
    }

    List<JsonNode> rules(String version,String selection) {
        if (!config.path("version").asText().equals(version)) throw new DomainError(400,"Unsupported screening rule version");
        if (selection.length()>500) throw new DomainError(400,"Screening rule selection too long");
        var wanted=selection.isEmpty()?Set.<String>of():new HashSet<>(Arrays.asList(selection.split(",",-1)));
        var result=new ArrayList<JsonNode>();
        for (JsonNode rule:config.path("rules")) if (selection.isEmpty() || wanted.remove(rule.path("id").asText())) result.add(rule);
        if (!wanted.isEmpty()) throw new DomainError(400,"Unknown screening rule selection");
        return List.copyOf(result);
    }

    ObjectNode screen(JsonNode profile,JsonNode objects,List<JsonNode> rules,String nextCursor) {
        if (!profile.path("product").isObject() || !profile.path("componentId").isTextual() || !objects.isArray() || objects.size()>100)
            throw new DomainError(422,"Scoped profile and bounded mapped-object evidence required");
        var result=MAPPER.createObjectNode();
        result.putObject("algorithm").put("id","RECOMMENDATION_SCREENING").put("version","1.0.0");
        result.put("componentId",profile.path("componentId").asText()).put("publicationStatus","RESEARCH_ONLY");
        result.put("authoritativeRecommendation",false);
        result.set("product",profile.path("product").deepCopy());
        result.set("sourceProfile",profile.deepCopy());
        var ruleSet=result.putObject("ruleSet");
        ruleSet.set("configuration",config.deepCopy());ruleSet.put("sha256",sha256);
        var selected=ruleSet.putArray("selectedRuleIds");for (var rule:rules) selected.add(rule.path("id").asText());
        var candidates=result.putArray("candidates");
        for (JsonNode object:objects) {
            if (!object.path("id").isTextual() || !object.path("sourceId").isTextual() || !object.path("categories").isArray()
                || !object.path("geometry").isObject()) throw new DomainError(422,"Mapped object identity, categories and geometry required");
            for (JsonNode rule:rules) {
                boolean matches=false;
                for (JsonNode category:object.path("categories")) if (category.asText().equals(rule.path("objectCategory").asText())) matches=true;
                if (!matches) continue;
                var candidate=candidates.addObject();
                candidate.put("id",profile.path("componentId").asText()+":"+object.path("id").asText()+":"+rule.path("id").asText());
                candidate.put("ruleId",rule.path("id").asText()).put("action",rule.path("action").asText())
                    .put("title",rule.path("title").asText()).put("rationale",rule.path("rationale").asText())
                    .put("evidenceClass","ASSOCIATED").put("status","REQUIRES_CHECKS");
                candidate.set("sourceObject",object.deepCopy());
                candidate.set("assumptions",rule.path("assumptions").deepCopy());
                candidate.set("additionalChecks",rule.path("additionalChecks").deepCopy());
                var checks=candidate.putArray("requiredChecks");
                for (JsonNode check:config.path("requiredChecks")) {
                    var item=checks.addObject();item.setAll((ObjectNode)check.deepCopy());item.put("status","UNKNOWN").putNull("value");
                }
                candidate.putObject("feasibility").putNull("value").put("nullReason","REQUIRED_SITE_CONSTRAINTS_UNASSESSED");
                candidate.putObject("waterAssumption").putNull("value").put("unit","litre/day").put("nullReason","WATER_REQUIREMENT_AND_SUPPLY_REVIEW_UNAVAILABLE");
                candidate.putObject("maintenanceAssumption").putNull("value").put("nullReason","MAINTENANCE_PLAN_AND_RESPONSIBILITY_UNAVAILABLE");
                candidate.putObject("temperatureReduction").putNull("value").put("nullReason","UNCALIBRATED_TEMPERATURE_DELTAS_DISABLED");
            }
        }
        result.put("status",candidates.isEmpty()?"NO_MAPPED_MATCH_ON_PAGE":"REQUIRES_CHECKS");
        if (nextCursor==null) result.putNull("nextCursor");else result.put("nextCursor",nextCursor);
        result.putArray("limitations")
            .add("Candidates screen individual mapped records; membership and geometry do not establish feasibility or need")
            .add("Mapped zero is not confirmed absence; OSM completeness and actual occupancy remain unknown")
            .add("2026 mapped objects and separate optical/thermal dates do not establish 2023 surface classes or causal drivers")
            .add("No cooling, temperature reduction, population benefit, personal risk or authoritative policy recommendation is established")
            .add("Rule scientific review PENDING; all inherited comparability, validation and release restrictions apply");
        return result;
    }
}

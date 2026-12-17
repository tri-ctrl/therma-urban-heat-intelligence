package org.therma;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;

/** ALG0121.0.0: policy screening over fixed [0,1] normalized metrics. */
final class PriorityEngine {
    record Weights(Double heat,Double exposure,Double feasibility) {}
    record Candidate(String id,Double heat,Double exposure,Double feasibility) {}
    record Score(Candidate candidate,Double score) {}
    static void validate(Weights w) {
        if (w==null || w.heat()==null || w.exposure()==null || w.feasibility()==null) throw new DomainError(422,"All three explicit policy weights required");
        double total=0;
        for (double value:List.of(w.heat(),w.exposure(),w.feasibility())) {
            if (!Double.isFinite(value) || value<0 || value>1) throw new DomainError(422,"Finite nonnegative weights required");total+=value;
        }
        if (Math.abs(total-1)>1e-9) throw new DomainError(422,"Policy weights must sum to1; no automatic renormalization");
    }
    private static List<Score> rank(List<Candidate> candidates,Weights w) {
        validate(w);var result=new ArrayList<Score>();
        for (var c:candidates) {
            for (Double v:Arrays.asList(c.heat(),c.exposure(),c.feasibility()))
                if (v!=null && (!Double.isFinite(v) || v<0 || v>1)) throw new DomainError(422,"Normalized metrics outside fixed0–1 bounds");
            Double score=c.heat()==null || c.exposure()==null || c.feasibility()==null ? null
                : w.heat()*c.heat()+w.exposure()*c.exposure()+w.feasibility()*c.feasibility();
            result.add(new Score(c,score));
        }
        result.sort(Comparator.comparing(Score::score,Comparator.nullsLast(Comparator.reverseOrder())).thenComparing(x->x.candidate().id()));
        return result;
    }
    static ObjectNode evaluate(ObjectMapper mapper,List<Candidate> candidates,Weights w) {
        if (candidates.isEmpty() || candidates.size()>20 || candidates.stream().map(Candidate::id).distinct().count()!=candidates.size())
            throw new DomainError(422,"Select1–20 distinct proposal versions");
        var result=mapper.createObjectNode();result.put("algorithmVersion","1.0.0").put("evidenceClass","ASSOCIATED")
            .put("missingPolicy","ALL_THREE_MANDATORY_NO_RENORMALIZATION").put("tieBreak","SCORE_DESC_THEN_VERSION_UUID_ASC");
        result.set("weights",mapper.valueToTree(w));
        var bounds=result.putObject("normalizationBounds");for(String key:List.of("heat","exposure","feasibility"))bounds.putArray(key).add(0).add(1);
        var ranked=rank(candidates,w);var alternatives=List.of(new Weights(1d,0d,0d),new Weights(0d,1d,0d),new Weights(0d,0d,1d));
        var sensitivity=result.putArray("sensitivity");var ranks=new HashMap<String,List<Integer>>();
        for (var weights:alternatives) {
            var row=sensitivity.addObject();row.set("weights",mapper.valueToTree(weights));var rows=row.putArray("ranks");int n=0;
            for(var scored:rank(candidates,weights)) {
                var r=rows.addObject();r.put("id",scored.candidate().id());
                if(scored.score()==null)r.putNull("rank");else {r.put("rank",++n);ranks.computeIfAbsent(scored.candidate().id(),x->new ArrayList<>()).add(n);}
            }
        }
        var rows=result.putArray("candidates");int n=0;
        for(var scored:ranked) {
            var c=scored.candidate();var row=rows.addObject();row.put("id",c.id());row.set("metrics",mapper.valueToTree(c));var missing=row.putArray("missingInputs");
            if(c.heat()==null)missing.add("HEAT_UNAVAILABLE");if(c.exposure()==null)missing.add("EXPOSURE_UNAVAILABLE");if(c.feasibility()==null)missing.add("FEASIBILITY_UNAVAILABLE");
            if(scored.score()==null)row.put("status","UNRANKED").putNull("score").putNull("rank").putNull("minimumRank").putNull("maximumRank");
            else {
                int current=++n;var values=ranks.get(c.id());values.add(current);
                row.put("status","RANKED").put("score",scored.score()).put("rank",current)
                    .put("minimumRank",Collections.min(values)).put("maximumRank",Collections.max(values));
            }
        }
        return result;
    }
}

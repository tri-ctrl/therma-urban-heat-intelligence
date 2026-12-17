package org.therma;

import java.time.*;
import java.util.*;

/** User-entered proposal assumptions are never observed geometry or scientific approval. */
final class ScenarioInputs {
    record Parameters(Double matureHeightM,Double crownDiameterM,Double seasonalTransmissivity,
        Double growthHorizonYears,Double irrigationLitresPerDay,Double assumedCostAed,
        String costDate,String costSource,String timeUtc,Double costQuantity,Double unitCostAed,String costUnit) {}
    record Selection(UUID projectId,UUID aoiVersionId,UUID hotspotRunId,UUID catalogueRunId,
        String componentId,UUID lstRunId,UUID vegetationRunId,int bufferMeters) {}
    static void validate(Selection s,Parameters p) {
        validateSelection(s);
        validateParameters(p);
    }
    static void validateParameters(Parameters p) {
        if (p==null) throw new DomainError(422,"Explicit nullable proposal parameters required");
        positive(p.matureHeightM(),200);positive(p.crownDiameterM(),100);
        bounded(p.seasonalTransmissivity(),1);bounded(p.growthHorizonYears(),200);
        bounded(p.irrigationLitresPerDay(),1_000_000);bounded(p.assumedCostAed(),1_000_000_000_000d);
        bounded(p.costQuantity(),1_000_000_000);bounded(p.unitCostAed(),1_000_000_000);
        if (p.costUnit()!=null && !List.of("m2","m","item").contains(p.costUnit())) throw new DomainError(422,"Cost unit must be m2, m, item or null");
        try {
            if (p.timeUtc()!=null) OffsetDateTime.parse(p.timeUtc());
            if (p.costDate()!=null) LocalDate.parse(p.costDate());
        } catch (java.time.format.DateTimeParseException ex) {throw new DomainError(422,"Use an offset-qualified scenario time and ISO cost date, or explicit null");}
        if (p.costSource()!=null && (p.costSource().isBlank() || p.costSource().length()>500))
            throw new DomainError(422,"Cost assumption source must be 1–500 characters or null");
    }
    static void validateSelection(Selection s) {
        if (s==null || s.projectId()==null || s.aoiVersionId()==null || s.hotspotRunId()==null || s.catalogueRunId()==null
            || s.componentId()==null || s.lstRunId()==null || s.vegetationRunId()==null)
            throw new DomainError(422,"Explicit scoped selection required");
        SpatialContextController.validate(s.bufferMeters(),s.componentId(),"",1);
    }
    private static void positive(Double v,double max) {
        bounded(v,max);if (v!=null && v==0) throw new DomainError(422,"Height and crown diameter must be positive or null");
    }
    private static void bounded(Double v,double max) {
        if (v!=null && (!Double.isFinite(v) || v<0 || v>max)) throw new DomainError(422,"Proposal parameter outside supported input bounds; use null for unknown");
    }
}

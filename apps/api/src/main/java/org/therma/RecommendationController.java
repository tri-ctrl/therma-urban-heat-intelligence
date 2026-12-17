package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
class RecommendationController {
    private final HeatProfileController profiles;
    private final JdbcTemplate db;
    private final ObjectMapper mapper;
    private final RecommendationEngine engine=new RecommendationEngine();
    RecommendationController(HeatProfileController profiles,JdbcTemplate db,ObjectMapper mapper) {
        this.profiles=profiles;this.db=db;this.mapper=mapper;
    }

    @GetMapping("/api/v1/hotspots/{id}/recommendations") @Transactional(readOnly=true,timeout=20)
    ObjectNode recommendations(@PathVariable String id,@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,
        @RequestParam UUID hotspotRunId,@RequestParam UUID catalogueRunId,@RequestParam UUID lstRunId,@RequestParam UUID vegetationRunId,
        @RequestParam(defaultValue="100") int bufferMeters,@RequestParam(defaultValue="") String cursor,
        @RequestParam(defaultValue="20") int limit,@RequestParam(defaultValue="1.0.0") String ruleSetVersion,
        @RequestParam(defaultValue="") String ruleIds,@RequestParam(required=false) UUID objectId,
        @RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        // This trusted boundary verifies membership, exact AOI, source algorithms and release purpose.
        var profile=profiles.profile(projectId,aoiVersionId,hotspotRunId,catalogueRunId,id,lstRunId,vegetationRunId,bufferMeters,purpose,auth);
        SpatialContextController.validate(bufferMeters,id,cursor,limit);
        var rules=engine.rules(ruleSetVersion,ruleIds);
        var categories=rules.stream().map(r->r.path("objectCategory").asText()).distinct().toList();
        var args=new ArrayList<Object>(List.of(bufferMeters,bufferMeters,aoiVersionId,projectId,hotspotRunId,id,projectId,catalogueRunId));
        args.add(projectId);args.add(catalogueRunId);
        args.add(cursor.isEmpty()?"00000000-0000-0000-0000-000000000000":cursor);
        args.add(objectId);args.add(objectId);
        args.addAll(categories);args.add(limit+1);
        String placeholders=String.join(",",Collections.nCopies(categories.size(),"?"));
        var objects=db.query(SpatialContextController.REGION+SpatialContextController.OBJECTS+"""
            SELECT o.id,o.source_id,o.categories::text,ST_AsGeoJSON(u.geom),
              ST_Area(ST_CollectionExtract(o.clipped,3)),
              CASE WHEN o.source_dimension=1 THEN ST_Length(ST_CollectionExtract(o.clipped,2)) ELSE 0 END
            FROM objects o JOIN therma.urban_object u ON u.id=o.id AND u.project_id=? AND u.run_id=?
            WHERE o.id>?::uuid AND (?::uuid IS NULL OR o.id=?::uuid)
              AND EXISTS (SELECT 1 FROM jsonb_array_elements_text(o.categories) c WHERE c IN (
            """+placeholders+")) ORDER BY o.id LIMIT ?",(rs,n)->{
                var row=mapper.createObjectNode();row.put("id",rs.getString(1)).put("sourceId",rs.getString(2));
                try {row.set("categories",mapper.readTree(rs.getString(3)));row.set("geometry",mapper.readTree(rs.getString(4)));}
                catch (Exception ex) {throw new IllegalStateException("Published object JSON invalid",ex);}
                row.put("clippedAreaM2",rs.getDouble(5)).put("clippedLengthM",rs.getDouble(6));return row;
            },args.toArray());
        boolean more=objects.size()>limit;if (more) objects=objects.subList(0,limit);
        String next=more?objects.getLast().path("id").asText():null;
        return engine.screen(mapper.valueToTree(profile),mapper.valueToTree(objects),rules,next);
    }
}

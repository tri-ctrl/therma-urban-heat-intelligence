package org.therma;

import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Read-only ALG-008 1.0.0: clipped metric context, never occupancy or historical inference. */
@RestController
class SpatialContextController {
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final PublishedEvidence evidence;
    SpatialContextController(JdbcTemplate db, ProjectAccess access, PublishedEvidence evidence) {
        this.db=db;this.access=access;this.evidence=evidence;
    }
    static void validate(int buffer, String component, String cursor, int limit) {
        if (!List.of(0,100,300,500).contains(buffer) || !component.matches("[0-9a-f]{64}")
            || (!cursor.isEmpty() && !cursor.matches("[0-9a-f-]{36}")) || limit<1 || limit>100)
            throw new DomainError(400,"Use a published component, metric buffer 0/100/300/500 m and a bounded object page");
        try {if (!cursor.isEmpty()) UUID.fromString(cursor);} catch (IllegalArgumentException ex) {throw new DomainError(400,"Invalid object cursor");}
    }
    // AOI coverage is geometrical support only. Unknown OSM completeness remains unknown.
    static final List<String> CONTEXT_LIMITATIONS = List.of("Retained OSM context covers only the approved AOI; outside-AOI portions are unavailable",
            "Mapped zero is not confirmed absence; OSM completeness is unknown",
            "2026 OSM snapshot is not contemporaneous with 2023 LST; no occupancy, canopy, cooling or causal inference",
            "Category memberships can overlap; category union areas and lengths must not be summed across categories");
    static final String REGION = """
        WITH region AS MATERIALIZED (
          SELECT CASE WHEN ?=0 THEN h.geom ELSE ST_Buffer(h.geom,?) END geom,
                 ST_Transform(a.geom,32640) aoi
          FROM therma.hotspot_component h JOIN control.aoi_version a ON a.id=?
          WHERE h.project_id=? AND h.run_id=? AND h.component_id=?
        ), clipped_region AS MATERIALIZED (SELECT geom,ST_Intersection(geom,aoi) covered FROM region)
        """;
    static final String OBJECTS = """
        , objects AS MATERIALIZED (
          SELECT DISTINCT ON (o.source_id) o.id,o.source_id,o.categories,ST_Dimension(o.geom) source_dimension,
                 ST_Intersection(ST_Transform(o.geom,32640),r.covered) clipped
          FROM therma.urban_object o CROSS JOIN clipped_region r
          WHERE o.project_id=? AND o.run_id=? AND NOT ST_IsEmpty(r.covered)
            AND ST_Intersects(o.geom,ST_Transform(r.covered,4326)) ORDER BY o.source_id,o.id
        )
        """;

    @GetMapping("/api/v1/spatial-context") @Transactional(readOnly=true,timeout=10)
    Map<String,Object> context(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,
        @RequestParam UUID hotspotRunId,@RequestParam UUID catalogueRunId,@RequestParam String componentId,
        @RequestParam(defaultValue="100") int bufferMeters,@RequestParam(defaultValue="") String cursor,
        @RequestParam(defaultValue="50") int limit,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        access.membership(projectId,auth,false);
        validate(bufferMeters,componentId,cursor,limit);
        var hotspot=evidence.source(projectId,aoiVersionId,hotspotRunId,"HOTSPOT_PERSISTENCE");
        var catalogue=evidence.source(projectId,aoiVersionId,catalogueRunId,"URBAN_OBJECTS");
        var product=AnalyticalProductPolicy.derive(List.of(hotspot,catalogue),CONTEXT_LIMITATIONS);
        AnalyticalProductPolicy.requirePurpose(product,purpose);
        Object[] regionArgs={bufferMeters,bufferMeters,aoiVersionId,projectId,hotspotRunId,componentId};
        var coverage=db.queryForList(REGION+"""
            SELECT ST_Area(geom) AS "requestedAreaM2",ST_Area(covered) AS "coveredAreaM2",
              ST_Area(covered)/NULLIF(ST_Area(geom),0) AS "withinRetainedAOIFraction"
            FROM clipped_region
            """,regionArgs);
        if (coverage.size()!=1) throw new DomainError(404,"Published component not found");
        var args=new ArrayList<Object>(Arrays.asList(regionArgs));args.add(projectId);args.add(catalogueRunId);
        var counts=db.queryForList(REGION+OBJECTS+"""
            SELECT category,count(*) AS "objectCount",
              ST_Area(ST_UnaryUnion(ST_Collect(ST_CollectionExtract(clipped,3)))) AS "unionAreaM2",
              COALESCE(ST_Length(ST_UnaryUnion(ST_Collect(CASE WHEN source_dimension=1 THEN ST_CollectionExtract(clipped,2) END))),0) AS "unionLengthM"
            FROM objects CROSS JOIN LATERAL jsonb_array_elements_text(categories) category
            GROUP BY category ORDER BY category
            """,args.toArray());
        int total=db.queryForObject(REGION+OBJECTS+"SELECT count(*) FROM objects",Integer.class,args.toArray());
        args.add(cursor.isEmpty()?"00000000-0000-0000-0000-000000000000":cursor);args.add(limit+1);
        var objects=db.queryForList(REGION+OBJECTS+"""
            SELECT id,source_id AS "sourceId",ST_Area(ST_CollectionExtract(clipped,3)) AS "clippedAreaM2",
              CASE WHEN source_dimension=1 THEN ST_Length(ST_CollectionExtract(clipped,2)) ELSE 0 END AS "clippedLengthM"
            FROM objects WHERE id>?::uuid ORDER BY id LIMIT ?
            """,args.toArray());
        boolean more=objects.size()>limit;if (more) objects=objects.subList(0,limit);
        Map<String,Object> result=new LinkedHashMap<>();
        result.put("algorithm",Map.of("id","SPATIAL_CONTEXT","version","1.0.0","crs","EPSG:32640"));
        result.put("projectId",projectId);result.put("aoiVersionId",aoiVersionId);result.put("componentId",componentId);
        result.put("bufferMeters",bufferMeters);result.put("product",product);result.put("purpose",purpose);
        var support=new LinkedHashMap<String,Object>(coverage.getFirst());
        support.put("sourceCompletenessFraction",null);support.put("completenessNullReason","OSM_COMPLETENESS_UNKNOWN");
        result.put("coverage",support);result.put("objectCount",total);result.put("categories",counts);
        result.put("items",objects);result.put("nextCursor",more?objects.getLast().get("id"):null);
        result.put("limitations",CONTEXT_LIMITATIONS);
        return result;
    }
}

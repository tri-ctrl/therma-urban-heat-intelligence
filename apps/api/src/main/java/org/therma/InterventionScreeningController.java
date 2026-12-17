package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Authoritative local footprint screening against the exact retained study inventory. */
@RestController
class InterventionScreeningController {
    enum Type { SHADE_STRUCTURE, TREE_PLANTING, COOL_SURFACE }
    record Origin(UUID segmentId, Double widthMeters) {}
    record Request(UUID projectId, UUID aoiVersionId, UUID catalogueRunId, Type interventionType,
                   JsonNode proposalGeometry, Origin origin, String purpose) {
        Request {
            if (proposalGeometry!=null && proposalGeometry.isNull()) proposalGeometry=null;
        }
    }

    static final String PEDESTRIAN_LINE = """
        GeometryType(geom) IN ('LINESTRING','MULTILINESTRING')
        AND (categories ?? 'PEDESTRIAN_PATH' OR tags->>'highway'='cycleway' AND tags->>'foot'='designated')
        """;
    private static final String REGION = """
        WITH requested AS (
          SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),4326) geom
        ), metric AS (
          SELECT ST_Transform(g.geom,32640) footprint, ST_Transform(a.geom,32640) aoi, g.geom original, a.geom boundary
          FROM requested g JOIN control.aoi_version a ON a.id=? AND a.project_id=?
          WHERE ST_Envelope(g.geom) @ ST_Expand(ST_Envelope(a.geom),0.1)
        )
        """;
    private static final String CLASSIFIED = """
        , inventory AS (
          SELECT id,source_id,geom,
            categories ?? 'BUILDING' AND ST_Dimension(geom)=2 AS building,
            ST_Dimension(geom)=2 AND (tags->>'natural' IN ('water','wetland','bay')
              OR tags->>'waterway' IN ('riverbank','dock') OR tags->>'landuse'='reservoir') AS water,
            (%s AND ST_Dimension(geom)=2 OR tags->>'natural' IN ('tree','tree_row')) AS vegetation,
            (categories ?? 'ROAD' AND tags->>'highway' NOT IN ('construction','proposed')
              AND NOT (%s)) AS transport,
            (tags->>'railway' IN ('rail','light_rail','tram','subway')
              OR tags->>'power' IN ('line','minor_line','tower','pole','substation','transformer')
              OR tags->>'man_made' IN ('utility_pole','street_cabinet')) AS infrastructure
          FROM therma.urban_object WHERE project_id=? AND run_id=?
        ), classified AS (
          SELECT id,source_id,geom,kind FROM inventory CROSS JOIN LATERAL
            (VALUES ('BUILDINGS',building),('WATER',water),('VEGETATION',vegetation),
                    ('TRANSPORT',transport),('INFRASTRUCTURE',infrastructure)) AS c(kind,eligible)
          WHERE eligible
        )
        """.formatted(VegetationAnalysis.VEGETATION, PEDESTRIAN_LINE);
    private static final String INTERSECTIONS = """
        , region AS (
          SELECT ST_Intersection(footprint,aoi) supported, ST_Intersection(ST_Buffer(footprint,100),aoi) nearby FROM metric
        ), near_objects AS (
          SELECT c.*, ST_Intersection(ST_Transform(c.geom,32640),r.nearby) nearby,
                 ST_Intersection(ST_Transform(c.geom,32640),r.supported) overlap
          FROM classified c CROSS JOIN region r
          WHERE ST_Intersects(c.geom,ST_Transform(r.nearby,4326))
        ), hits AS (
          SELECT *, ST_CollectionExtract(overlap,ST_Dimension(geom)+1) hit FROM near_objects
        ), ranked AS (
          SELECT *, row_number() OVER (PARTITION BY kind ORDER BY ST_IsEmpty(hit),id) AS rank FROM hits
        ), counts AS (
          SELECT kind,count(*) available FROM classified GROUP BY kind
        ), local AS (
          SELECT kind,count(*) nearby_count,count(*) FILTER (WHERE NOT ST_IsEmpty(hit)) hit_count,
            ST_Area(ST_UnaryUnion(ST_Collect(ST_CollectionExtract(hit,3)))) area_m2,
            ST_Length(ST_UnaryUnion(ST_Collect(ST_CollectionExtract(hit,2)))) length_m
          FROM ranked GROUP BY kind
        )
        SELECT counts.kind,available,COALESCE(nearby_count,0) nearby_count,COALESCE(hit_count,0) hit_count,
          COALESCE(area_m2,0) area_m2,COALESCE(length_m,0) length_m,
          id,source_id, CASE WHEN ST_NPoints(nearby)<=500 THEN ST_AsGeoJSON(ST_Transform(nearby,4326),9) END nearby,
          CASE WHEN NOT ST_IsEmpty(hit) AND ST_NPoints(hit)<=500 THEN ST_AsGeoJSON(ST_Transform(hit,4326),9) END highlight
        FROM counts LEFT JOIN local USING(kind) LEFT JOIN ranked ON ranked.kind=counts.kind AND rank<=60
        ORDER BY counts.kind,rank
        """;
    private static final List<String> INVENTORIES = List.of("BUILDINGS","WATER","VEGETATION","TRANSPORT","INFRASTRUCTURE");
    static final List<String> LIMITATIONS = List.of(
        "Spatial research screening only. Site feasibility, engineering design, land ownership, rights of way, underground utilities, regulatory approval, topography and accessibility are unknown.",
        "Observed overlaps are mapped records in a retained OSM snapshot. Inventory completeness and positional accuracy are unknown. A lack of mapped conflicts leaves unmapped obstacles unresolved.",
        "Building and water tests use polygon interiors with positive-area overlap. Water includes mapped wetland and reservoir polygons; the historical WorldCover shares do not locate water within individual cells.",
        "Vegetation uses retained mapped polygons and tagged trees or tree rows. Footprint overlaps do not measure canopy, root zones or required clearance.",
        "Transport and utility features are mapped geometry. Centre lines and points do not establish asset widths, rights of way, subsurface alignments or clearance.",
        "Pedestrian segment width is a user assumption. Nearby counts describe mapped records within 100 m and authorized AOI support; category counts can overlap.",
        "Dates are independent. © OpenStreetMap contributors / ODbL. Review PENDING; independent validation NOT_PERFORMED; comparability DRAFT."
    );
    private final JdbcTemplate db;
    private final StudyController study;
    private final PublishedEvidence evidence;
    private final JobController jobs;
    private final ObjectMapper mapper;

    InterventionScreeningController(JdbcTemplate db, StudyController study, PublishedEvidence evidence, JobController jobs, ObjectMapper mapper) {
        this.db=db; this.study=study; this.evidence=evidence; this.jobs=jobs; this.mapper=mapper;
    }

    static void validate(Request r) {
        if (r==null || r.projectId()==null || r.aoiVersionId()==null || r.interventionType()==null)
            throw new DomainError(422,"Exact study and intervention type required");
        if (!"RESEARCH".equals(r.purpose())) throw new DomainError(409,"Intervention screening is local RESEARCH only");
        if (r.proposalGeometry()==null && r.origin()==null) throw new DomainError(422,"Draw a footprint or choose a retained pedestrian segment");
        if (r.proposalGeometry()!=null) validateFootprint(r.proposalGeometry());
        if (r.origin()!=null && (r.catalogueRunId()==null || r.origin().segmentId()==null || r.origin().widthMeters()==null
            || !Double.isFinite(r.origin().widthMeters()) || r.origin().widthMeters()<1 || r.origin().widthMeters()>30))
            throw new DomainError(422,"Choose a retained pedestrian segment and enter a full footprint width of 1–30 m");
    }

    static void validateFootprint(JsonNode geometry) {
        QueryGeometry.validate(geometry,0);
        if (!geometry.path("type").asText().equals("Polygon"))
            throw new DomainError(422,"Candidate footprint requires a WGS84 Polygon");
    }

    static boolean evaluates(Type type, String kind) {
        return switch (kind) {
            case "VEGETATION" -> type!=Type.SHADE_STRUCTURE;
            case "TRANSPORT" -> type!=Type.COOL_SURFACE;
            default -> true;
        };
    }

    static String outcome(boolean evaluates, boolean supported, long inventoryCount, long hitCount) {
        if (!evaluates) return "NOT_EVALUATED";
        if (!supported || inventoryCount==0) return "INSUFFICIENT_EVIDENCE";
        return hitCount>0 ? "CONFLICT_DETECTED" : "NO_CONFLICT_DETECTED";
    }

    AnalyticalProductPolicy.Source catalogue(Request r) {
        return r.catalogueRunId()==null ? null : evidence.source(r.projectId(),r.aoiVersionId(),r.catalogueRunId(),"URBAN_OBJECTS");
    }

    @PostMapping("/api/v1/scenarios/screening")
    @Transactional(readOnly=true,timeout=8)
    ObjectNode screen(@RequestBody Request r, Authentication auth) {
        validate(r); study.scope(r.projectId(),r.aoiVersionId(),auth);
        if (!"REAL".equals(db.queryForObject("SELECT data_mode FROM control.project WHERE id=?",String.class,r.projectId())))
            throw new DomainError(404,"Active REAL study required");
        return calculate(r,catalogue(r));
    }

    ObjectNode calculate(Request r, AnalyticalProductPolicy.Source source) {
        var segment=r.origin()==null ? null : segment(r);
        JsonNode geometry=r.proposalGeometry()==null ? jobs.parse((String)segment.get("footprint")) : r.proposalGeometry();
        validate(new Request(r.projectId(),r.aoiVersionId(),r.catalogueRunId(),r.interventionType(),geometry,r.origin(),r.purpose()));
        var supports=db.queryForList(REGION+"""
            SELECT ST_IsValid(footprint) AND ST_IsValid(original) valid, ST_Area(footprint) area,
              ST_CoveredBy(footprint,ST_Buffer(aoi,5000)) nearby,
              CASE WHEN ST_IsValid(footprint) AND ST_IsValid(original) THEN ST_CoveredBy(original,boundary) END covered,
              CASE WHEN ST_IsValid(footprint) THEN ST_Area(ST_Intersection(footprint,aoi)) END supported_area,
              CASE WHEN ST_IsValid(footprint) THEN ST_AsGeoJSON(ST_Transform(ST_Difference(footprint,aoi),4326),9) END outside
            FROM metric
            """,geometry.toString(),r.aoiVersionId(),r.projectId());
        if (supports.isEmpty()) throw new DomainError(422,"Candidate is outside the supported study vicinity");
        var support=supports.getFirst();
        double area=((Number)support.get("area")).doubleValue();
        if (!Boolean.TRUE.equals(support.get("valid")) || !Boolean.TRUE.equals(support.get("nearby")) || !(area>0 && area<=25_000_000))
            throw new DomainError(422,"Use a valid positive-area polygon at most 25 km² and within 5 km of the study");
        boolean covered=Boolean.TRUE.equals(support.get("covered"));
        double supported=covered ? area : Math.min(area,((Number)support.get("supported_area")).doubleValue());
        var result=mapper.createObjectNode().put("algorithmVersion","1.0.0").put("metricCrs","EPSG:32640")
            .put("dataMode","REAL").put("publicationStatus","RESEARCH_ONLY").put("exportAllowed",false)
            .put("interventionType",r.interventionType().name()).put("requestedAreaM2",area)
            .put("supportedAreaM2",supported).put("aoiCoverageFraction",supported/area).put("coveredByStudy",covered);
        result.set("proposalGeometry",geometry);
        if (segment==null) result.putNull("origin");
        else {
            segment.remove("footprint");
            result.set("origin",mapper.valueToTree(segment));
        }
        if (source==null) result.putNull("source");
        else result.putObject("source").put("runId",source.runId().toString()).put("manifestSha256",source.manifestSha256())
            .set("summary",source.manifest().path("result").path("summary"));
        result.set("limitations",mapper.valueToTree(LIMITATIONS));
        var checks=result.putArray("constraints");
        checks.addObject().put("kind","STUDY_BOUNDARY").put("status",covered?"NO_CONFLICT_DETECTED":"CONFLICT_DETECTED")
            .put("reason",covered?"FOOTPRINT_WITHIN_AUTHORIZED_AOI":"FOOTPRINT_EXTENDS_OUTSIDE_AUTHORIZED_AOI")
            .put("overlapAreaM2",Math.max(0,area-supported)).putNull("overlapLengthM").putNull("hitCount").putNull("inventoryCount");
        var overlays=result.putObject("overlays");
        if (!covered) feature(overlays.putArray("STUDY_BOUNDARY"),jobs.parse((String)support.get("outside")),"STUDY_BOUNDARY",r.aoiVersionId().toString(),true);
        var byKind=new HashMap<String,List<Map<String,Object>>>();
        if (source!=null && supported>0) {
            var size=db.queryForMap("""
                SELECT count(*) records,coalesce(sum(ST_NPoints(geom)),0) vertices FROM therma.urban_object WHERE project_id=? AND run_id=?
                """,r.projectId(),r.catalogueRunId());
            if (((Number)size.get("records")).longValue()>20_000 || ((Number)size.get("vertices")).longValue()>500_000)
                throw new DomainError(422,"Retained catalogue exceeds screening geometry bounds");
            var rows=db.queryForList(REGION+CLASSIFIED+INTERSECTIONS,geometry.toString(),r.aoiVersionId(),r.projectId(),r.projectId(),r.catalogueRunId());
            for (var row:rows) byKind.computeIfAbsent((String)row.get("kind"),k->new ArrayList<>()).add(row);
        }
        for (String kind:INVENTORIES) {
            var rows=byKind.getOrDefault(kind,List.of());
            var summary=rows.isEmpty()?Map.<String,Object>of():rows.getFirst();
            long available=((Number)summary.getOrDefault("available",0)).longValue();
            long hitCount=((Number)summary.getOrDefault("hit_count",0)).longValue();
            boolean evaluates=evaluates(r.interventionType(),kind);
            String reason=!evaluates?"CONTEXT_ONLY_FOR_INTERVENTION":source==null?"NO_RETAINED_CATALOGUE_SELECTED":
                supported<=0?"NO_AUTHORIZED_AOI_SUPPORT":available==0?"NO_SUPPORTED_RECORDS_IN_RETAINED_INVENTORY":
                hitCount>0?"MAPPED_GEOMETRY_OVERLAP":"NO_OVERLAP_IN_RETAINED_MAPPED_RECORDS";
            var check=checks.addObject().put("kind",kind).put("status",outcome(evaluates,supported>0,available,hitCount)).put("reason",reason);
            check.set("inventoryCount",source==null || supported<=0?null:mapper.valueToTree(available));
            check.set("hitCount",available==0?null:mapper.valueToTree(hitCount));
            check.set("overlapAreaM2",available==0?null:mapper.valueToTree(summary.get("area_m2")));
            check.set("overlapLengthM",available==0?null:mapper.valueToTree(summary.get("length_m")));
            var ids=check.putArray("displayedIntersectionSourceIds");
            var features=overlays.putArray(kind);
            int shown=0;
            for (var row:rows) {
                if (row.get("id")==null) continue;
                String id=(String)row.get("source_id");
                if (row.get("nearby") instanceof String near) feature(features,jobs.parse(near),kind,id,false);
                if (row.get("highlight") instanceof String highlight) {
                    feature(features,jobs.parse(highlight),kind,id,true);
                    ids.add(id); shown++;
                }
            }
            check.put("intersectionDisplayPartial",shown<hitCount);
        }
        for (var kind:List.of("LAND_OWNERSHIP","UNDERGROUND_UTILITIES","REGULATORY_APPROVAL","ENGINEERING_FEASIBILITY"))
            checks.addObject().put("kind",kind).put("status","NOT_EVALUATED").put("reason","NO_SUPPORTED_SITE_EVIDENCE")
                .putNull("inventoryCount").putNull("hitCount").putNull("overlapAreaM2").putNull("overlapLengthM");
        result.set("nearbyContext",source==null || supported<=0?null:mapper.valueToTree(nearby(r,geometry)));
        if (!result.path("nearbyContext").isObject()) result.put("nearbyContextNullReason",source==null?"NO_RETAINED_CATALOGUE_SELECTED":"NO_AUTHORIZED_AOI_SUPPORT");
        return result;
    }

    private Map<String,Object> segment(Request r) {
        var rows=db.queryForList("""
            SELECT id::text AS "segmentId",source_id AS "sourceId",source_version AS "sourceVersion",?::float8 AS "widthMeters",
                   ST_Length(ST_Transform(geom,32640)) AS "mappedLengthM",
                   ST_AsGeoJSON(ST_Transform(ST_Buffer(ST_Transform(geom,32640),?/2,'endcap=flat quad_segs=4'),4326),15) footprint
            FROM therma.urban_object WHERE project_id=? AND run_id=? AND %s AND id=? AND ST_NPoints(geom)<=256
            """.formatted(PEDESTRIAN_LINE),r.origin().widthMeters(),r.origin().widthMeters(),
            r.projectId(),r.catalogueRunId(),r.origin().segmentId());
        if (rows.size()!=1) throw new DomainError(404,"Supported pedestrian segment unavailable in exact retained catalogue");
        return rows.getFirst();
    }

    private Map<String,Object> nearby(Request r, JsonNode geometry) {
        return db.queryForMap(REGION+"""
            , zones AS (
              SELECT ST_Buffer(footprint,100) requested, ST_Intersection(ST_Buffer(footprint,100),aoi) supported FROM metric
            ), objects AS (
              SELECT categories, (%s) pedestrian, CASE WHEN (%s) THEN ST_Intersection(ST_Transform(geom,32640),supported) END path
              FROM therma.urban_object CROSS JOIN zones WHERE project_id=? AND run_id=?
                AND ST_Intersects(geom,ST_Transform(supported,4326))
            ), totals AS (
              SELECT count(*) FILTER (WHERE pedestrian AND ST_Length(path)>0) AS "pedestrianSegments",
                     coalesce(ST_Length(ST_UnaryUnion(ST_Collect(ST_CollectionExtract(path,2)))),0) AS "pedestrianLengthM",
                     count(*) FILTER (WHERE categories ?? 'SCHOOL') schools,
                     count(*) FILTER (WHERE categories ?? 'HOSPITAL') hospitals,
                     count(*) FILTER (WHERE categories ?? 'PARK') parks,
                     count(*) FILTER (WHERE categories ?? 'BUS_STOP') AS "transportStops"
              FROM objects
            )
            SELECT totals.*, 100 AS "distanceMeters", ST_Area(supported)/NULLIF(ST_Area(requested),0) AS "aoiCoverageFraction" FROM totals CROSS JOIN zones
            """.formatted(PEDESTRIAN_LINE, PEDESTRIAN_LINE),
            geometry.toString(),r.aoiVersionId(),r.projectId(),r.projectId(),r.catalogueRunId());
    }

    private static void feature(com.fasterxml.jackson.databind.node.ArrayNode array, JsonNode geometry, String kind, String id, boolean intersection) {
        var feature=array.addObject().put("type","Feature");
        feature.set("geometry",geometry);
        feature.putObject("properties").put("constraint",kind).put("sourceId",id).put("intersection",intersection);
    }
}

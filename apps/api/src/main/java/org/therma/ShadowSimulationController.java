package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.time.*;
import java.time.format.*;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

/** Read-only partial building projection. Retained source authorization precedes calculation. */
@RestController
class ShadowSimulationController {
    record Query(UUID projectId,UUID aoiVersionId,UUID catalogueRunId,JsonNode geometry,
        UUID objectId,int bufferMeters,String date,String localTime,String timezone,String purpose, boolean pedestrianMode, boolean comparePedestrian) {}
    record InterventionRequest(UUID projectId, UUID aoiVersionId, UUID catalogueRunId, String purpose,
                               InterventionSimulation.Context context, InterventionSimulation.Proposal proposal) {}

    private static final String PEDESTRIAN_LINES =
        "project_id=? AND run_id=? AND " + InterventionScreeningController.PEDESTRIAN_LINE;
    private static final Set<String> FACILITIES = Set.of("SCHOOL", "HOSPITAL", "PARK", "BUS_STOP");
    private static final List<String> PATH_TAGS = List.of("highway", "footway", "crossing", "crossing:markings",
        "access", "foot", "surface", "width", "lit", "wheelchair", "bridge", "tunnel", "covered", "layer", "incline");
    private final JdbcTemplate db;private final StudyController study;private final PublishedEvidence evidence;
    private final JobController jobs;private final SolarService solar;
    private final java.util.concurrent.Semaphore slots=new java.util.concurrent.Semaphore(1,true);
    ShadowSimulationController(JdbcTemplate db,StudyController study,PublishedEvidence evidence,JobController jobs,SolarService solar) {
        this.db=db;this.study=study;this.evidence=evidence;this.jobs=jobs;this.solar=solar;
    }
    static void validate(Query q) {
        if(q==null || q.projectId()==null || q.aoiVersionId()==null || q.catalogueRunId()==null) throw new DomainError(422,"Exact study and retained catalogue required");
        if(!"RESEARCH".equals(q.purpose())) throw new DomainError(409,"Shadow simulation is local RESEARCH only; scientific release and export are not approved");
        if(!Set.of(0,100,300,500).contains(q.bufferMeters()) || q.geometry()!=null && q.objectId()!=null) throw new DomainError(422,"One geographic support and0/100/300/500mcontext buffer required");
        if (q.comparePedestrian() && !q.pedestrianMode())
            throw new DomainError(422, "Time comparison requires pedestrian shading mode");
        if (q.pedestrianMode() && ((q.objectId() == null) != (q.bufferMeters() == 0)))
            throw new DomainError(422, "Pedestrian facility context requires a selected facility and a 100, 300 or 500 m buffer");
        if(q.geometry()!=null) {QueryGeometry.validate(q.geometry(),0);if(!q.geometry().path("type").asText().equals("Polygon")) throw new DomainError(422,"Shadow geographic selection requires a polygon");}
        try {
            if(q.date()==null || q.localTime()==null || q.timezone()==null || q.timezone().length()>64 || !q.date().matches("[0-9]{4}-[0-9]{2}-[0-9]{2}") || !q.localTime().matches("[0-9]{2}:[0-9]{2}")) throw new DateTimeException("Invalid local time");
            var date=LocalDate.parse(q.date());var time=LocalTime.parse(q.localTime());var zone=ZoneId.of(q.timezone());
            if(date.getYear()<1900 || date.getYear()>2100 || time.getMinute()%15!=0 || zone.getRules().getValidOffsets(LocalDateTime.of(date,time)).size()!=1) throw new DateTimeException("Unsupported time");
        } catch(DateTimeException ex) {throw new DomainError(422,"Explicit unambiguous local date/time1900–2100,15minute step and IANA timezone required");}
    }
    @PostMapping("/api/v1/gis/shadows")
    ObjectNode simulate(@RequestBody Query q,Authentication auth) {
        return calculate(q, null, auth);
    }

    @PostMapping("/api/v1/scenarios/intervention-preview")
    ObjectNode preview(@RequestBody InterventionRequest request, Authentication auth) {
        if (!"RESEARCH".equals(request.purpose())) throw new DomainError(409, "Intervention simulation is local RESEARCH only");
        InterventionSimulation.validate(request.proposal());
        return calculate(InterventionSimulation.query(request.projectId(), request.aoiVersionId(), request.catalogueRunId(),
            request.context()), request.proposal(), auth);
    }

    ObjectNode calculate(Query q, InterventionSimulation.Proposal proposal, Authentication auth) {
        validate(q);study.scope(q.projectId(),q.aoiVersionId(),auth);
        if (proposal != null) {
            InterventionSimulation.validate(proposal);
            if (!"REAL".equals(db.queryForObject("SELECT data_mode FROM control.project WHERE id=?", String.class, q.projectId())))
                throw new DomainError(404, "Active REAL study required");
        }
        var source=evidence.source(q.projectId(),q.aoiVersionId(),q.catalogueRunId(),"URBAN_OBJECTS");
        if(!slots.tryAcquire()) throw new DomainError(429,"Shadow simulation capacity busy; retry");
        try {
            String aoi=db.queryForObject("SELECT ST_AsGeoJSON(geom,15) FROM control.aoi_version WHERE project_id=? AND id=?",String.class,q.projectId(),q.aoiVersionId());
            JsonNode requested=q.geometry()==null?jobs.parse(aoi):q.geometry();
            Map<String, Object> facility = null;
            if(q.objectId()!=null) {
                // Use the same EPSG:32640 object buffers as FacilityComparisonController.
                var rows=db.queryForList("""
                    SELECT source_id, categories::text, tags->>'name' AS name,
                    CASE WHEN ST_NPoints(geom)<=10000 THEN
                        ST_AsGeoJSON(ST_Transform(CASE WHEN ?>0 THEN ST_Buffer(ST_Transform(geom,32640),?)
                            ELSE ST_Transform(geom,32640) END,4326),15) END geometry
                    FROM therma.urban_object WHERE project_id=? AND run_id=? AND id=?
                    """,q.bufferMeters(),q.bufferMeters(),q.projectId(),q.catalogueRunId(),q.objectId());
                if(rows.size()!=1) throw new DomainError(404,"Selected facility/building unavailable in exact catalogue");
                var row = rows.getFirst();
                if (row.get("geometry") == null) throw new DomainError(422, "Selected object exceeds the geometry complexity limit");
                if (q.pedestrianMode()) {
                    var categories = jobs.parse((String)row.get("categories"));
                    var kinds = new ArrayList<String>();
                    categories.forEach(category -> { if (FACILITIES.contains(category.asText())) kinds.add(category.asText()); });
                    if (kinds.isEmpty()) throw new DomainError(422, "Choose a retained school, hospital, park or transport stop");
                    facility = new LinkedHashMap<>();
                    facility.put("id", q.objectId());
                    facility.put("sourceId", row.get("source_id"));
                    facility.put("name", row.get("name"));
                    facility.put("categories", kinds);
                    facility.put("bufferMeters", q.bufferMeters());
                }
                requested=jobs.parse((String)row.get("geometry"));
            }
            var size=db.queryForMap("SELECT count(*) objects,COALESCE(sum(ST_NPoints(geom)),0) vertices FROM therma.urban_object WHERE project_id=? AND run_id=? AND categories ?? 'BUILDING'",q.projectId(),q.catalogueRunId());
            if(((Number)size.get("objects")).longValue()>2000 || ((Number)size.get("vertices")).longValue()>50000) throw new DomainError(422,"UNSUPPORTED: retained inventory exceeds2000objects/50000vertices; no truncation");
            var rows=db.queryForList("SELECT id,source_id,height_m,base_m,height_class,height_null_reason,tags::text,ST_AsGeoJSON(geom,15) geometry FROM "+BuildingMorphology.from(false)+" WHERE project_id=? AND run_id=? AND categories ?? 'BUILDING' ORDER BY source_id",q.projectId(),q.catalogueRunId());
            var objects=new ArrayList<Map<String,Object>>();
            for(var row:rows) {
                var tags=jobs.parse((String)row.get("tags"));var o=new LinkedHashMap<String,Object>();
                o.put("id",row.get("id"));o.put("sourceId",row.get("source_id"));o.put("geometry",jobs.parse((String)row.get("geometry")));
                o.put("heightM",row.get("height_m"));o.put("baseM",row.get("base_m"));o.put("heightClass",row.get("height_class"));o.put("heightNullReason",row.get("height_null_reason"));
                o.put("heightSource",tags.path("source:height").asText(tags.path("height:source").asText("OSM height tag; measurement method and accuracy UNKNOWN")));objects.add(o);
            }
            var input=new LinkedHashMap<String,Object>(Map.of("aoi",jobs.parse(aoi),"requested",requested,"objects",objects,"date",q.date(),"localTime",q.localTime(),"timezone",q.timezone(),"catalogueRunId",q.catalogueRunId()));
            if (q.pedestrianMode()) {
                input.put("paths", pedestrianLines(q));
                input.put("comparePedestrian", q.comparePedestrian());
            }
            if (proposal != null) input.put("intervention", proposal);
            var result=(ObjectNode)solar.shadows(input);
            if (facility != null)
                result.set("pedestrianFacility", new com.fasterxml.jackson.databind.ObjectMapper().valueToTree(facility));
            result.set("parameters",new com.fasterxml.jackson.databind.ObjectMapper().valueToTree(q));
            result.set("source",new com.fasterxml.jackson.databind.ObjectMapper().valueToTree(Map.of("runId",q.catalogueRunId(),"manifestSha256",source.manifestSha256(),"summary",source.manifest().path("result").path("summary"))));
            result.put("dataMode","REAL");result.put("exportAllowed",false);result.put("reviewStatus","PENDING");result.put("independentValidation","NOT_PERFORMED");result.put("comparabilityStatus","DRAFT");
            result.set("limitations",new com.fasterxml.jackson.databind.ObjectMapper().valueToTree(List.of(
                "Modelled shadow from supported buildings only. PARTIAL local geometric research; no independently validated real-world shadow accuracy or complete shade coverage.",
                "Flat horizontal reference surface is an assumption, not measured terrain. Terrain/slope effects, existing tree/canopy shadows, weather, refraction, transmission and roof shape are unsupported.",
                "Opaque vertical prisms use retained source top/base heights above local ground. Height measurement method, accuracy, positional and vertical compatibility are UNKNOWN. Levels are never converted to height. Unknown heights contribute unknown shadows, never zero-height buildings.",
                "Complete retained source footprints cast before clipping to the receiver. Inventory completeness UNKNOWN; objects outside the AOI can cast into it and the surrounding inventory is incomplete. Maximum required caster search distance is reported, not evidence that this inventory covers it.",
                "Union all projected prisms, subtract all mapped polygon footprints as an assumed occupied ground mask, then clip to authorized AOI and requested geometry. Elevated-base open ground beneath mapped footprints is conservatively excluded. Building roofs and actual ground accessibility are not modelled.",
                "EPSG32640 flat metric sweeps use a local true-geodesic direction and UTM scale/convergence per object. Parallel sunlight uses the reported study reference location. Areas use EPSG6933; fraction denominator is AOI-supported requested area including mapped footprints.",
                "Unmodelled areas are UNKNOWN. The current OSM snapshot does not reconstruct past buildings. Simulation time is independent from satellite LST/NDVI observation time; no temperature, cooling, comfort, health, intervention benefit or mobility prediction.",
                "Geometric software domain: solar elevation5–90degrees, maximum10000mshadow,2000objects/50000footprintvertices. Unsupported limits return a reason and no truncated result. No complete shade duration is calculated.",
                "© OpenStreetMap contributors / ODbL. Source and population redistribution restrictions remain. TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT. No scientific or external release.")));
            if (q.pedestrianMode()) {
                var limits = (com.fasterxml.jackson.databind.node.ArrayNode)result.get("limitations");
                limits.add("Mapped pedestrian lines include explicitly tagged shared cycleways. Generic road centre lines, crossing points and areas do not contribute line length. Inventory and access completeness are unknown.");
                limits.add("Lengths are planimetric in EPSG:32640. Grade-separated, covered and mapped building footprint portions remain unresolved. Mapped line length is measured within the request; only eligible lines inside authorized AOI support enter the fraction denominator.");
                limits.add("Geographic totals union coincident geometry. Per-source segment lengths can overlap and must not be summed. Shading results do not establish access, route connectivity or verified accessibility.");
            }
            if (proposal != null) {
                var limits = (com.fasterxml.jackson.databind.node.ArrayNode)result.get("limitations");
                limits.add("User-proposed geometry is hypothetical. The canopy is an opaque elevated horizontal footprint; the hypothetical crown is an opaque horizontal ellipse at a user-assumed elevation. No supports, measured tree properties, growth or seasonal transmission are modelled.");
                limits.add("Additional modelled shade is proposed geometric shade outside the supported building shadow union. Actual additional shade is unknown because the baseline is incomplete. Remaining line lengths have unresolved shade.");
                limits.add("Cool surfaces retain the footprint and a material assumption only. Temperature reduction, comfort, health, construction feasibility and financial returns are outside the model.");
                result.put("publicationStatus", "RESEARCH_ONLY");
            }
            return result;
        } finally {slots.release();}
    }

    private List<Map<String,Object>> pedestrianLines(Query q) {
        var size = db.queryForMap("SELECT count(*) AS paths, COALESCE(sum(ST_NPoints(geom)),0) AS vertices FROM therma.urban_object WHERE " + PEDESTRIAN_LINES,
            q.projectId(), q.catalogueRunId());
        if (((Number)size.get("paths")).longValue() > 2000 || ((Number)size.get("vertices")).longValue() > 50000)
            throw new DomainError(422, "Retained pedestrian inventory exceeds 2000 paths or 50000 vertices");
        var rows = db.queryForList("""
            SELECT id, source_id, source_version, source_updated_at, timestamp_null_reason, tags::text, ST_AsGeoJSON(geom,15) AS geometry
            FROM therma.urban_object WHERE
            """ + PEDESTRIAN_LINES + " ORDER BY source_id", q.projectId(), q.catalogueRunId());
        var paths = new ArrayList<Map<String,Object>>();
        for (var row : rows) {
            var tags = jobs.parse((String)row.get("tags"));
            var attributes = new LinkedHashMap<String,String>();
            for (var key : PATH_TAGS) if (tags.path(key).isTextual()) attributes.put(key, tags.path(key).asText());
            var path = new LinkedHashMap<String,Object>();
            path.put("id", row.get("id"));
            path.put("sourceId", row.get("source_id"));
            path.put("sourceVersion", row.get("source_version"));
            var timestamp = (java.sql.Timestamp)row.get("source_updated_at");
            path.put("sourceUpdatedAt", timestamp == null ? null : timestamp.toInstant().toString());
            path.put("timestampNullReason", row.get("timestamp_null_reason"));
            String highway = attributes.getOrDefault("highway", "mapped_pedestrian_path");
            path.put("classification", "cycleway".equals(highway) ? "FOOT_DESIGNATED_SHARED_CYCLEWAY"
                : attributes.getOrDefault("footway", highway).toUpperCase(Locale.ROOT));
            path.put("attributes", attributes);
            path.put("geometry", jobs.parse((String)row.get("geometry")));
            path.put("gradeExclusion", hasStructure(attributes, "bridge") || hasStructure(attributes, "tunnel")
                || hasStructure(attributes, "covered") || !attributes.getOrDefault("layer", "0").equals("0")
                ? "GRADE_SEPARATED_OR_COVERED_LINE" : null);
            paths.add(path);
        }
        return paths;
    }

    private static boolean hasStructure(Map<String,String> tags, String key) {
        return tags.containsKey(key) && !"no".equals(tags.get(key));
    }

}

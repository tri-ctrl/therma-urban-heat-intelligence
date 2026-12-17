package org.therma;

import com.fasterxml.jackson.databind.*;
import java.sql.*;
import java.util.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.*;
import org.springframework.http.*;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1")
class WorkspaceController {
    record ProjectRequest(String name, String dataMode) {}
    record AoiRequest(String name, JsonNode geometry, UUID predecessorVersionId) {}
    record MemberRequest(String role) {}
    record Project(UUID id, String name, String dataMode, String createdAt) {}
    record AoiVersion(UUID id, UUID aoiId, UUID projectId, String name, int version, JsonNode geometry, String createdAt, boolean archived) {}
    record Page<T>(List<T> items, String nextCursor) {}
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final ObjectMapper json;
    private final int metricSrid;
    private final double maxArea;
    WorkspaceController(JdbcTemplate db, ProjectAccess access, ObjectMapper json, @Value("${therma.aoi.metric-srid}") int srid,
                        @Value("${therma.aoi.max-area-m2}") double maxArea) {
        this.db = db; this.access = access; this.json = json; this.metricSrid = srid; this.maxArea = maxArea;
    }
    private final RowMapper<Project> projectMapper = (r, i) -> new Project(r.getObject("id", UUID.class), r.getString("name"), r.getString("data_mode"), r.getTimestamp("created_at").toInstant().toString());
    private AoiVersion aoiMapper(ResultSet r, int i) throws SQLException {
        try { return new AoiVersion(r.getObject("id", UUID.class), r.getObject("aoi_id", UUID.class), r.getObject("project_id", UUID.class),
            r.getString("name"), r.getInt("version"), json.readTree(r.getString("geometry")), r.getTimestamp("created_at").toInstant().toString(), r.getBoolean("archived")); }
        catch (com.fasterxml.jackson.core.JsonProcessingException error) { throw new SQLException("Invalid stored geometry", error); }
    }
    private static final String AOI_SELECT = "SELECT v.*, a.archived, public.ST_AsGeoJSON(v.geom, 15) AS geometry FROM control.aoi a JOIN LATERAL (SELECT * FROM control.aoi_version WHERE aoi_id=a.id ORDER BY version DESC LIMIT 1) v ON true ";
    private static String name(String name) {
        if (name == null || name.isBlank() || name.length() > 160) throw new DomainError(422, "Name must contain 1 to 160 characters");
        return name.strip();
    }
    private static UUID cursor(String cursor) {
        if (cursor == null) return null;
        try { return UUID.fromString(cursor); } catch (IllegalArgumentException e) { throw new DomainError(400, "Invalid pagination cursor"); }
    }
    private static void limit(int limit) { if (limit < 1 || limit > 100) throw new DomainError(400, "Limit must be between 1 and 100"); }
    private <T> Page<T> page(List<T> values, int limit, java.util.function.Function<T, UUID> id) {
        boolean more = values.size() > limit;
        List<T> items = more ? values.subList(0, limit) : values;
        return new Page<>(items, more ? id.apply(items.getLast()).toString() : null);
    }
    @GetMapping("/projects")
    Page<Project> projects(Authentication auth, @RequestParam(required=false) String cursor, @RequestParam(defaultValue="50") int limit) {
        limit(limit); UUID after = cursor(cursor);
        return page(db.query("SELECT p.* FROM control.project p JOIN control.project_member m ON m.project_id=p.id WHERE m.subject=? AND (?::uuid IS NULL OR p.id>?::uuid) ORDER BY p.id LIMIT ?", projectMapper, access.subject(auth), after, after, limit + 1), limit, Project::id);
    }
    @org.springframework.security.access.prepost.PreAuthorize("hasAnyRole('admin','planner','analyst')")
    @PostMapping("/projects") @ResponseStatus(HttpStatus.CREATED) @Transactional
    Project createProject(@RequestBody ProjectRequest request, Authentication auth) {
        access.identityWriter(auth); String projectName = name(request.name());
        if (!List.of("REAL", "SYNTHETIC").contains(Objects.toString(request.dataMode(), ""))) throw new DomainError(422, "Choose REAL or SYNTHETIC explicitly");
        UUID id = UUID.randomUUID();
        db.update("INSERT INTO control.project(id,name,data_mode) VALUES (?,?,?)", id, projectName, request.dataMode());
        db.update("INSERT INTO control.project_member(project_id,subject,role) VALUES (?,?,'admin')", id, access.subject(auth));
        access.audit(id, auth, "PROJECT_CREATED", id);
        return project(id, auth);
    }
    @GetMapping("/projects/{projectId}")
    Project project(@PathVariable UUID projectId, Authentication auth) {
        access.membership(projectId, auth, false);
        return db.queryForObject("SELECT * FROM control.project WHERE id=?", projectMapper, projectId);
    }
    @PutMapping("/projects/{projectId}/members/{memberSubject}") @ResponseStatus(HttpStatus.NO_CONTENT) @Transactional
    void member(@PathVariable UUID projectId, @PathVariable String memberSubject, @RequestBody MemberRequest request, Authentication auth) {
        if (!access.membership(projectId, auth, true).equals("admin")) throw new DomainError(403, "Project admin access required");
        access.lock(projectId);
        if (memberSubject.isBlank() || memberSubject.length() > 255 || !List.of("admin", "planner", "analyst", "reviewer").contains(Objects.toString(request.role(), ""))) throw new DomainError(422, "Invalid member or project role");
        if (memberSubject.equals(access.subject(auth))) throw new DomainError(409, "Use another project admin to change your own membership");
        db.update("INSERT INTO control.project_member(project_id,subject,role) VALUES (?,?,?) ON CONFLICT (project_id,subject) DO UPDATE SET role=EXCLUDED.role", projectId, memberSubject, request.role());
        access.audit(projectId, auth, "MEMBERSHIP_UPDATED", projectId);
    }
    @GetMapping("/projects/{projectId}/aois")
    Page<AoiVersion> aois(@PathVariable UUID projectId, Authentication auth, @RequestParam(required=false) String cursor, @RequestParam(defaultValue="50") int limit) {
        access.membership(projectId, auth, false); limit(limit); UUID after = cursor(cursor);
        return page(db.query(AOI_SELECT + "WHERE a.project_id=? AND NOT a.archived AND (?::uuid IS NULL OR a.id>?::uuid) ORDER BY a.id LIMIT ?", this::aoiMapper, projectId, after, after, limit + 1), limit, AoiVersion::aoiId);
    }
    @GetMapping("/projects/{projectId}/aois/{aoiId}")
    AoiVersion aoi(@PathVariable UUID projectId, @PathVariable UUID aoiId, Authentication auth) {
        access.membership(projectId, auth, false);
        List<AoiVersion> values = db.query(AOI_SELECT + "WHERE a.project_id=? AND a.id=?", this::aoiMapper, projectId, aoiId);
        if (values.isEmpty()) throw new DomainError(404, "AOI not found");
        return values.getFirst();
    }
    @PostMapping("/projects/{projectId}/aois") @ResponseStatus(HttpStatus.CREATED) @Transactional
    AoiVersion version(@PathVariable UUID projectId, @RequestBody AoiRequest request, Authentication auth) throws com.fasterxml.jackson.core.JsonProcessingException {
        access.membership(projectId, auth, true); access.lock(projectId);
        String aoiName = name(request.name()); GeometryValidator.validate(request.geometry());
        String geometry = json.writeValueAsString(request.geometry());
        try {
            Map<String, Object> validity = db.queryForMap("WITH g AS (SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON(?),4326) geom) SELECT public.ST_IsValid(geom) valid, public.ST_IsEmpty(geom) empty, CASE WHEN public.ST_IsValid(geom) THEN public.ST_Area(public.ST_Transform(geom,?)) ELSE NULL END area FROM g", geometry, metricSrid);
            if (!Boolean.TRUE.equals(validity.get("valid")) || Boolean.TRUE.equals(validity.get("empty")) || !(validity.get("area") instanceof Number area) || !Double.isFinite(area.doubleValue()) || area.doubleValue() <= 0 || area.doubleValue() > maxArea)
                throw new DomainError(422, "Geometry must have valid nonempty topology and projected area within the configured AOI limit");
        } catch (org.springframework.jdbc.BadSqlGrammarException | org.springframework.dao.DataIntegrityViolationException error) { throw new DomainError(422, "Geometry cannot be processed in the project metric CRS"); }
        UUID aoiId = UUID.randomUUID(); int version = 1;
        if (request.predecessorVersionId() != null) {
            List<UUID> matches = db.queryForList("SELECT aoi_id FROM control.aoi_version WHERE id=? AND project_id=?", UUID.class, request.predecessorVersionId(), projectId);
            if (matches.isEmpty()) throw new DomainError(404, "Predecessor not found");
            aoiId = matches.getFirst();
            AoiVersion current = aoi(projectId, aoiId, auth);
            if (current.archived() || !current.id().equals(request.predecessorVersionId())) throw new DomainError(409, "AOI changed or archived; reload before editing");
            version = current.version() + 1;
        } else db.update("INSERT INTO control.aoi(id,project_id) VALUES (?,?)", aoiId, projectId);
        UUID versionId = UUID.randomUUID();
        db.update("INSERT INTO control.aoi_version(id,aoi_id,project_id,version,name,geom) VALUES (?,?,?,?,?,public.ST_SetSRID(public.ST_GeomFromGeoJSON(?),4326))", versionId, aoiId, projectId, version, aoiName, geometry);
        access.audit(projectId, auth, "AOI_VERSION_CREATED", versionId);
        return aoi(projectId, aoiId, auth);
    }
    @DeleteMapping("/projects/{projectId}/aois/{aoiId}") @ResponseStatus(HttpStatus.NO_CONTENT) @Transactional
    void archive(@PathVariable UUID projectId, @PathVariable UUID aoiId, Authentication auth) {
        access.membership(projectId, auth, true); access.lock(projectId); aoi(projectId, aoiId, auth);
        db.update("UPDATE control.aoi SET archived=true WHERE id=? AND project_id=?", aoiId, projectId);
        access.audit(projectId, auth, "AOI_ARCHIVED", aoiId);
    }
}

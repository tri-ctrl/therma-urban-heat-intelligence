package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.HttpStatus;

@RestController
class ScenarioController {
    record DraftRequest(ScenarioInputs.Selection selection,UUID objectId,String ruleId,String ruleSetVersion,
        JsonNode proposalGeometry,ScenarioInputs.Parameters parameters,UUID predecessorVersionId,
        InterventionScreeningController.Type interventionType,InterventionScreeningController.Origin origin,
        InterventionSimulation.Definition interventionSimulation) {}
    private final ProjectAccess access;
    private final RecommendationController recommendations;
    private final JdbcTemplate db;
    private final ObjectMapper mapper;
    private final SolarService solar;
    private final StudyController study;
    private final PublishedEvidence published;
    private final InterventionScreeningController screening;
    private final ShadowSimulationController shadows;
    ScenarioController(ProjectAccess access,RecommendationController recommendations,JdbcTemplate db,ObjectMapper mapper,SolarService solar,
        StudyController study,PublishedEvidence published,InterventionScreeningController screening,ShadowSimulationController shadows) {
        this.access=access;this.recommendations=recommendations;this.db=db;this.mapper=mapper;this.solar=solar;
        this.study=study;this.published=published;this.screening=screening;this.shadows=shadows;
    }
    @PostMapping("/api/v1/scenarios") @ResponseStatus(HttpStatus.CREATED) @Transactional(timeout=65)
    @org.springframework.security.access.prepost.PreAuthorize("hasAnyRole('admin','planner','analyst')")
    ObjectNode save(@RequestBody DraftRequest request,Authentication auth) {
        if (request.selection()==null || request.selection().projectId()==null) throw new DomainError(422,"Scoped proposal selection required");
        var s=request.selection();access.membership(s.projectId(),auth,true);
        if (request.interventionType()!=null) return saveIntervention(request,auth);
        if (request.origin()!=null || request.interventionSimulation()!=null) throw new DomainError(422,"A pedestrian origin requires an intervention type");
        ScenarioInputs.validate(s,request.parameters());GeometryValidator.validate(request.proposalGeometry());
        if (request.objectId()==null || request.ruleId()==null || request.ruleId().isBlank() || request.ruleSetVersion()==null)
            throw new DomainError(422,"Select one versioned mapped-object candidate");
        var screening=recommendations.recommendations(s.componentId(),s.projectId(),s.aoiVersionId(),s.hotspotRunId(),s.catalogueRunId(),
            s.lstRunId(),s.vegetationRunId(),s.bufferMeters(),"",1,request.ruleSetVersion(),request.ruleId(),request.objectId(),"RESEARCH",auth);
        if (screening.path("candidates").size()!=1) throw new DomainError(422,"Selected mapped object and rule do not match the scoped context");
        String geometry=request.proposalGeometry().toString();
        var validity=db.queryForMap("""
            WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(?),4326) geom)
            SELECT ST_IsValid(g.geom) valid,ST_IsEmpty(g.geom) empty,
              CASE WHEN ST_IsValid(g.geom) THEN ST_CoveredBy(g.geom,a.geom) ELSE false END covered,
              CASE WHEN ST_IsValid(g.geom) THEN ST_Area(ST_Transform(g.geom,32640)) ELSE NULL END area
            FROM g JOIN control.aoi_version a ON a.id=? AND a.project_id=?
            """,geometry,s.aoiVersionId(),s.projectId());
        if (!Boolean.TRUE.equals(validity.get("valid")) || Boolean.TRUE.equals(validity.get("empty")) || !Boolean.TRUE.equals(validity.get("covered"))
            || !(validity.get("area") instanceof Number area) || !Double.isFinite(area.doubleValue()) || area.doubleValue()<=0)
            throw new DomainError(422,"Proposal must be a valid positive-area polygon within the exact approved AOI; geometry does not establish feasibility");
        var definition=definition(request);
        definition.remove(List.of("interventionType","origin","interventionSimulation"));
        var source=mapper.createObjectNode();source.set("candidate",screening.path("candidates").get(0));
        source.set("ruleSet",screening.path("ruleSet"));source.set("profile",screening.path("sourceProfile"));
        return persist(request,definition,source,geometry,area.doubleValue(),auth);
    }

    private ObjectNode saveIntervention(DraftRequest request, Authentication auth) {
        var s=request.selection();
        if (s.aoiVersionId()==null || s.componentId()!=null || s.hotspotRunId()!=null || s.bufferMeters()!=0
            || request.objectId()!=null || request.ruleId()!=null || request.ruleSetVersion()!=null || request.proposalGeometry()==null)
            throw new DomainError(422,"Candidate versions require an explicit footprint and geographic study selection");
        study.scope(s.projectId(),s.aoiVersionId(),auth);
        if (!"REAL".equals(db.queryForObject("SELECT data_mode FROM control.project WHERE id=?",String.class,s.projectId())))
            throw new DomainError(404,"Active REAL study required");
        ScenarioInputs.validateParameters(request.parameters());
        var input=new InterventionScreeningController.Request(s.projectId(),s.aoiVersionId(),s.catalogueRunId(),request.interventionType(),
            request.proposalGeometry(),request.origin(),"RESEARCH");
        InterventionScreeningController.validate(input);
        var catalogue=screening.catalogue(input);
        var sources=new ArrayList<AnalyticalProductPolicy.Source>();
        if (catalogue!=null) sources.add(catalogue);
        if (s.lstRunId()!=null) sources.add(published.source(s.projectId(),s.aoiVersionId(),s.lstRunId(),"COG_PREPARE"));
        if (s.vegetationRunId()!=null) sources.add(published.source(s.projectId(),s.aoiVersionId(),s.vegetationRunId(),"VEGETATION"));
        var result=screening.calculate(input,catalogue);
        if (!result.path("coveredByStudy").asBoolean())
            throw new DomainError(422,"Edit the proposed footprint to lie within the authorized study before saving");
        var product=sources.isEmpty() ? new AnalyticalProductPolicy.Product(AnalyticalProductPolicy.State.EXPLORATORY,
            "PENDING","NOT_PERFORMED",false,InterventionScreeningController.LIMITATIONS,List.of())
            : AnalyticalProductPolicy.derive(sources,InterventionScreeningController.LIMITATIONS);
        // Immutable evidence includes metrics and lineage. Display geometry is generated on demand.
        result.remove(List.of("overlays","proposalGeometry"));
        var source=mapper.createObjectNode();
        source.set("screening",result);
        source.set("product",mapper.valueToTree(product));
        var definition=definition(request);
        definition.remove(List.of("objectId","ruleId","ruleSetVersion"));
        if (request.interventionSimulation() != null) {
            var config = request.interventionSimulation();
            var proposal = new InterventionSimulation.Proposal(request.interventionType(), request.proposalGeometry(), config.assumptions());
            var simulation = shadows.calculate(InterventionSimulation.query(s.projectId(), s.aoiVersionId(), s.catalogueRunId(),
                config.context()), proposal, auth);
            retainSimulation(simulation);
            source.set("interventionSimulation", simulation);
            ((ObjectNode)definition.get("interventionSimulation")).put("methodVersion", InterventionSimulation.VERSION);
        } else {
            definition.remove("interventionSimulation");
        }
        return persist(request,definition,source,request.proposalGeometry().toString(),result.path("requestedAreaM2").asDouble(),auth);
    }

    private static void retainSimulation(ObjectNode result) {
        result.remove(List.of("buildingLayer","shadowLayer","requestedGeometry","supportedGeometry","excludedObjects"));
        if (result.get("pedestrian") instanceof ObjectNode walking)
            walking.remove(List.of("infrastructureLayer","shadedLayer","unresolvedLayer"));
        if (result.get("intervention") instanceof ObjectNode intervention)
            intervention.remove(List.of("proposedGeometryLayer","proposedShadowLayer","combinedShadowLayer","additionalShadowLayer","additionalPedestrianLayer"));
    }

    private ObjectNode definition(DraftRequest request) {
        var definition=(ObjectNode)mapper.valueToTree(request);
        definition.remove("predecessorVersionId");
        if (request.parameters().timeUtc()!=null)
            ((ObjectNode)definition.path("parameters")).put("timeUtc",java.time.OffsetDateTime.parse(request.parameters().timeUtc()).toInstant().toString());
        return definition;
    }

    private ObjectNode persist(DraftRequest request,ObjectNode definition,ObjectNode source,String geometry,double area,Authentication auth) {
        var s=request.selection();
        // Serialize proposal versions without blocking concurrent audit FK key-share locks.
        db.queryForObject("SELECT id FROM control.project WHERE id=? FOR NO KEY UPDATE",UUID.class,s.projectId());
        UUID id=UUID.randomUUID(),scenario=id;
        int version=1;
        if (request.predecessorVersionId()!=null) {
            var previous=read(request.predecessorVersionId(),s.projectId(),"RESEARCH",auth);
            var old=previous.path("definition");
            for (String key:List.of("selection","objectId","ruleId","interventionType","origin"))
                if (!old.path(key).equals(definition.path(key)))
                    throw new DomainError(409,"A scenario version must retain its original scoped candidate");
            scenario=UUID.fromString(previous.path("scenarioId").asText());
            Integer latest=db.queryForObject("SELECT max(version) FROM therma.scenario_version WHERE project_id=? AND scenario_id=?",Integer.class,s.projectId(),scenario);
            if (latest!=previous.path("version").asInt()) throw new DomainError(409,"Scenario changed; reload the latest version before saving");
            version=latest+1;
        }
        db.update("""
            INSERT INTO therma.scenario_version(id,scenario_id,project_id,aoi_version_id,version,predecessor_version_id,
              definition,source_evidence,proposal_geom,proposal_area_m2,created_by)
            VALUES (?,?,?,?,?,?,?::jsonb,?::jsonb,ST_SetSRID(ST_GeomFromGeoJSON(?),4326),?,?)
            """,id,scenario,s.projectId(),s.aoiVersionId(),version,request.predecessorVersionId(),definition.toString(),source.toString(),geometry,area,access.subject(auth));
        access.audit(s.projectId(),auth,"SCENARIO_VERSION_CREATED",id);
        return read(id,s.projectId(),"RESEARCH",auth);
    }
    @GetMapping("/api/v1/scenarios/{id}") @Transactional(readOnly=true,timeout=10)
    ObjectNode read(@PathVariable UUID id,@RequestParam UUID projectId,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        access.membership(projectId,auth,false);
        var rows=db.queryForList("SELECT id,scenario_id,version,predecessor_version_id,definition::text,source_evidence::text,proposal_area_m2,created_at FROM therma.scenario_version WHERE id=? AND project_id=?",id,projectId);
        if (rows.isEmpty()) throw new DomainError(404,"Scenario version not found");
        var row=rows.getFirst();var result=mapper.createObjectNode();
        try {result.set("definition",mapper.readTree((String)row.get("definition")));result.set("sourceEvidence",mapper.readTree((String)row.get("source_evidence")));}
        catch (Exception ex) {throw new IllegalStateException("Stored proposal JSON invalid",ex);}
        boolean intervention=result.path("definition").hasNonNull("interventionType");
        if (intervention && !"RESEARCH".equals(purpose)) throw new DomainError(409,"Intervention candidate versions are available for local research only");
        var product=intervention ? result.path("sourceEvidence").path("product") : result.path("sourceEvidence").path("profile").path("product");
        AnalyticalProductPolicy.requirePurpose(mapper.convertValue(product,AnalyticalProductPolicy.Product.class),purpose);
        result.put("id",id.toString()).put("scenarioId",row.get("scenario_id").toString()).put("projectId",projectId.toString())
            .put("version",((Number)row.get("version")).intValue()).put("createdAt",((java.sql.Timestamp)row.get("created_at")).toInstant().toString())
            .put("proposalAreaM2",((Number)row.get("proposal_area_m2")).doubleValue()).put("dataMode","REAL")
            .put("status","PROPOSAL_ONLY").put("publicationStatus","RESEARCH_ONLY");
        result.put("latestVersion",db.queryForObject("SELECT max(version) FROM therma.scenario_version WHERE project_id=? AND scenario_id=?",Integer.class,projectId,row.get("scenario_id")));
        if (row.get("predecessor_version_id")==null) result.putNull("predecessorVersionId");else result.put("predecessorVersionId",row.get("predecessor_version_id").toString());
        result.set("product",product.deepCopy());
        if (result.path("sourceEvidence").get("interventionSimulation") instanceof ObjectNode simulationEvidence)
            simulationEvidence.put("scenarioVersionId",id.toString());
        result.putArray("limitations").add("All edited geometry and parameters are user proposals/assumptions, not observations or evidence of feasibility")
            .add(result.path("definition").hasNonNull("interventionSimulation")
                ? "The saved version retains partial geometric research inputs and evidence"
                : "Saving performs structural/spatial input checks only; it does not execute a scientific model")
            .add("Actual shadow requires suitable geometry/heights and forcing; cooling and comfort remain unavailable");
        return result;
    }
    @GetMapping("/api/v1/scenarios") @Transactional(readOnly=true,timeout=5)
    Map<String,Object> catalogue(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,
        @RequestParam(defaultValue="") String cursor,@RequestParam(defaultValue="25") int limit,Authentication auth) {
        access.membership(projectId,auth,false);
        if(limit<1 || limit>100 || (!cursor.isEmpty() && !cursor.matches("[0-9a-f-]{36}"))) throw new DomainError(400,"Bounded proposal page required");
        try {if(!cursor.isEmpty()) UUID.fromString(cursor);}catch(IllegalArgumentException e) {throw new DomainError(400,"Invalid proposal cursor");}
        if(db.queryForObject("SELECT count(*) FROM control.aoi_version v JOIN control.aoi a ON a.id=v.aoi_id WHERE v.id=? AND v.project_id=? AND NOT a.archived",Integer.class,aoiVersionId,projectId)!=1) throw new DomainError(404,"Active study not found");
        var rows=db.queryForList("SELECT id,scenario_id AS \"scenarioId\",version,created_at AS \"createdAt\",proposal_area_m2 AS \"proposalAreaM2\",ST_AsGeoJSON(proposal_geom,9) geometry,COALESCE(definition->>'ruleId', definition->>'interventionType') AS \"ruleId\" FROM therma.scenario_version v WHERE project_id=? AND aoi_version_id=? AND id>?::uuid AND NOT EXISTS(SELECT 1 FROM therma.scenario_version newer WHERE newer.project_id=v.project_id AND newer.scenario_id=v.scenario_id AND newer.version>v.version) ORDER BY id LIMIT ?",projectId,aoiVersionId,cursor.isEmpty()?"00000000-0000-0000-0000-000000000000":cursor,limit+1);
        boolean more=rows.size()>limit;if(more)rows=rows.subList(0,limit);
        for(var row:rows) try {row.put("geometry",mapper.readTree((String)row.get("geometry")));}catch(Exception e) {throw new IllegalStateException("Invalid proposal geometry",e);}
        var result=new LinkedHashMap<String,Object>();result.put("items",rows);result.put("nextCursor",more?rows.getLast().get("id"):null);
        result.put("classification","USER_PROPOSAL; RESEARCH_ONLY; footprint is not shadow or cooling");return result;
    }
    @PostMapping("/api/v1/scenarios/{id}/simulate") @Transactional(timeout=55)
    @org.springframework.security.access.prepost.PreAuthorize("hasAnyRole('admin','planner','analyst')")
    ObjectNode simulate(@PathVariable UUID id,@RequestParam UUID projectId,@RequestParam(defaultValue="RESEARCH") String purpose,Authentication auth) {
        access.membership(projectId,auth,true);var draft=read(id,projectId,purpose,auth);
        var definition = draft.path("definition");
        if (definition.hasNonNull("interventionType")) {
            var input = definition.path("interventionSimulation");
            if (!InterventionSimulation.VERSION.equals(input.path("methodVersion").asText()))
                throw new DomainError(409,"This proposal version does not have a supported pinned intervention simulation");
            var selection = mapper.convertValue(definition.path("selection"), ScenarioInputs.Selection.class);
            var pinned = draft.path("sourceEvidence").path("interventionSimulation");
            var source = published.source(projectId, selection.aoiVersionId(), selection.catalogueRunId(), "URBAN_OBJECTS");
            if (!source.manifestSha256().equals(pinned.path("source").path("manifestSha256").asText()))
                throw new DomainError(409,"Pinned retained source differs from the available catalogue");
            var proposal = new InterventionSimulation.Proposal(
                InterventionScreeningController.Type.valueOf(definition.path("interventionType").asText()),
                definition.get("proposalGeometry"), mapper.convertValue(input.path("assumptions"), InterventionSimulation.Assumptions.class));
            var context = mapper.convertValue(input.path("context"), InterventionSimulation.Context.class);
            var simulation = shadows.calculate(InterventionSimulation.query(projectId, selection.aoiVersionId(),
                selection.catalogueRunId(), context), proposal, auth);
            return simulation.put("scenarioVersionId", id.toString());
        }
        var result=mapper.createObjectNode();result.put("scenarioVersionId",id.toString()).put("status","UNAVAILABLE");
        result.set("product",draft.path("product").deepCopy());
        result.putObject("shadow").putNull("value").put("nullReason","SUITABLE_HEIGHT_DSM_GEOMETRY_AND_FORCING_UNAVAILABLE");
        result.putObject("temperatureReduction").putNull("value").put("nullReason","UNCALIBRATED_TEMPERATURE_DELTAS_DISABLED");
        var missing=result.putArray("missingInputs").add("VERIFIED_BASELINE_HEIGHT_DSM_GEOMETRY").add("PAIRED_FORCING_AND_OPTICAL_ASSUMPTIONS");
        var time=draft.path("definition").path("parameters").path("timeUtc");
        if (time.isNull() || time.isMissingNode()) {
            result.putNull("solarPosition").put("solarNullReason","SCENARIO_TIME_UNAVAILABLE");missing.add("OFFSET_QUALIFIED_SCENARIO_TIME");
        } else {
            var location=db.queryForMap("SELECT ST_Y(ST_PointOnSurface(proposal_geom)) latitude,ST_X(ST_PointOnSurface(proposal_geom)) longitude FROM therma.scenario_version WHERE id=? AND project_id=?",id,projectId);
            var position=solar.position(time.asText(),((Number)location.get("latitude")).doubleValue(),((Number)location.get("longitude")).doubleValue());
            result.set("solarPosition",position);result.putNull("solarNullReason");
            if (!position.path("status").asText().equals("AVAILABLE")) missing.add("SOLAR_GEOMETRY_"+position.path("status").asText());
        }
        result.put("shadowAlgorithmVersion","1.0.0");
        result.putObject("shadeHours").putNull("value").put("nullReason","SUITABLE_DSM_OPTICAL_INPUTS_AND_15_MINUTE_FORCING_UNAVAILABLE");
        result.putArray("requiredSources").add("Licensed QA-reviewed local DSM/building heights with ground datum, resolution, timestamps and sufficient surrounding context")
            .add("Suitable dated canopy/optical properties and matched baseline/proposal forcing; user assumptions alone are insufficient")
            .add("Scoped pedestrian segments for segment shade fractions; no occupancy or temperature inference");
        result.put("jobId",(String)null).put("publicationStatus","RESEARCH_ONLY");
        access.audit(projectId,auth,"SCENARIO_INPUT_CHECKED",id);
        return result;
    }
}

package org.therma;

import com.fasterxml.jackson.databind.*;
import java.time.Instant;
import java.util.*;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Authoritative research export gate; display preferences cannot authorize redistribution or release. */
@RestController
class GisExportController {
    record Feature(String kind,UUID runId,String id) {}
    record Request(UUID projectId,UUID aoiVersionId,UUID thermalRunId,UUID opticalRunId,UUID hotspotRunId,UUID catalogueRunId,
        UUID populationRunId,UUID proposalVersionId,String componentId,String basemapId,Feature feature,boolean includeGeometry,String purpose) {}
    private final StudyController study;private final PublishedEvidence evidence;private final GisController gis;private final BasemapController basemaps;
    private final ScenarioController scenarios;private final ProjectAccess access;private final ObjectMapper mapper;
    GisExportController(StudyController study,PublishedEvidence evidence,GisController gis,BasemapController basemaps,ScenarioController scenarios,ProjectAccess access,ObjectMapper mapper) {
        this.study=study;this.evidence=evidence;this.gis=gis;this.basemaps=basemaps;this.scenarios=scenarios;this.access=access;this.mapper=mapper;
    }
    @PostMapping("/api/v1/gis/exports") @Transactional(timeout=15)
    JsonNode export(@RequestBody Request r,Authentication auth) {
        if(r.projectId()==null || r.aoiVersionId()==null) throw new DomainError(422,"Exact authorized study required");
        study.scope(r.projectId(),r.aoiVersionId(),auth);
        var refs=new LinkedHashMap<String,UUID>();if(r.thermalRunId()!=null)refs.put("COG_PREPARE",r.thermalRunId());if(r.opticalRunId()!=null)refs.put("VEGETATION",r.opticalRunId());if(r.hotspotRunId()!=null)refs.put("HOTSPOT_PERSISTENCE",r.hotspotRunId());if(r.catalogueRunId()!=null)refs.put("URBAN_OBJECTS",r.catalogueRunId());
        List<AnalyticalProductPolicy.Source> sources=new ArrayList<>();for(var entry:refs.entrySet())sources.add(evidence.source(r.projectId(),r.aoiVersionId(),entry.getValue(),entry.getKey()));
        var product=AnalyticalProductPolicy.derive(sources);String purpose=r.purpose()==null?"RESEARCH_EXPORT":r.purpose();AnalyticalProductPolicy.requirePurpose(product,purpose);
        var registry=mapper.valueToTree(basemaps.list(r.projectId(),auth));JsonNode base=null;
        for(var item:registry.path("items"))if(item.path("id").asText().equals(r.basemapId()==null?"offline-light":r.basemapId()))base=item;
        if(base==null)throw new DomainError(422,"Selected configured basemap unavailable");
        boolean snapshotAllowed=base.path("kind").asText().equals("BACKGROUND") || base.path("exportAllowed").asBoolean(false);
        if(r.populationRunId()!=null) {evidence.source(r.projectId(),r.aoiVersionId(),r.populationRunId(),"POPULATION");snapshotAllowed=false;}
        var content=mapper.createObjectNode();content.put("schemaVersion","3.0.0").put("exportClass","RESEARCH_ONLY").put("dataMode","REAL").put("generatedAt",Instant.now().toString())
            .put("projectId",r.projectId().toString()).put("aoiVersionId",r.aoiVersionId().toString()).put("mapSnapshotAllowed",snapshotAllowed)
            .put("comparabilityStatus","DRAFT").put("independentValidation","NOT_PERFORMED");
        if(r.populationRunId()!=null) {content.set("populationMetadata",PopulationController.product());content.put("populationExportRestriction","METADATA_ONLY; population values/assets excluded; map snapshots disabled");}
        content.set("sourceIdentity",mapper.valueToTree(refs));content.set("product",mapper.valueToTree(product));content.set("basemap",base);
        var lineage=content.putArray("sourceLineage");
        for(var source:sources) {
            var item=lineage.addObject().put("runId",source.runId().toString()).put("manifestSha256",source.manifestSha256());
            String parent=source.manifest().path("sourceRunId").asText();
            if(parent.isBlank()) item.putNull("sourceRunId").put("sourceRunIdNullReason","DIRECT_PUBLISHED_RUN; see product provenance");
            else item.put("sourceRunId",parent).putNull("sourceRunIdNullReason");
        }
        if(r.componentId()!=null && !r.componentId().isEmpty()) {
            if(r.hotspotRunId()==null) throw new DomainError(422,"Selected component requires its exact publication");
            JsonNode selected=mapper.valueToTree(gis.features(r.projectId(),r.aoiVersionId(),r.hotspotRunId(),"hotspot",r.componentId(),"","","",1,auth));
            if(selected.path("items").isEmpty()) throw new DomainError(404,"Selected component unavailable");content.put("componentId",r.componentId());
        } else content.putNull("componentId");
        content.putNull("geometry");content.put("geometryNullReason","NO_PERMITTED_SELECTED_GEOMETRY_REQUESTED");
        if(r.feature()!=null) {
            var f=r.feature();
            if(f.kind()==null || f.id()==null || f.id().isBlank()) throw new DomainError(422,"Selected stable feature identity required");
            var l=GisController.layer(f.kind());
            if(f.runId()==null || !f.runId().equals(refs.get(l.algorithm()))) throw new DomainError(422,"Feature must match exact selected source");
            var page=gis.features(r.projectId(),r.aoiVersionId(),f.runId(),f.kind(),f.id(),"","","",1,auth);
            JsonNode json=mapper.valueToTree(page);if(json.path("items").isEmpty())throw new DomainError(404,"Selected published feature unavailable");
            content.set("selectedFeature",json);if(r.includeGeometry()) {content.set("geometry",json.path("items").get(0).path("geometry"));content.putNull("geometryNullReason");}
        }
        if(r.proposalVersionId()!=null) {
            var version=scenarios.read(r.proposalVersionId(),r.projectId(),purpose,auth);
            if(!version.path("definition").path("selection").path("aoiVersionId").asText().equals(r.aoiVersionId().toString())) throw new DomainError(422,"Proposal AOI version mismatch");
            content.set("proposal",version);
            if(r.includeGeometry()) {if(r.feature()!=null)throw new DomainError(422,"Choose one feature or proposal geometry per export");content.set("geometry",version.path("definition").path("proposalGeometry"));content.putNull("geometryNullReason");}
        }
        content.putArray("attribution").add(base.path("attribution").asText()).add("USGS Landsat Collection2 Level2; Copernicus Sentinel2 where selected").add("© OpenStreetMap contributors / ODbL where selected").add("ESA WorldCover2021 historical context where selected");
        content.putArray("limitations").add("Authorized local research only; no external publication or scientific/operational release authorized")
            .add("Native source timestamps, QA, units, licences and resolution are retained in product provenance; source dates are independent")
            .add("Proposal geometry is a user assumption, not shadow, cooling, exposure or intervention effect; proposal baseline can differ from the displayed date")
            .add("LST is not air temperature or UTCI; unknown scientific values remain null; current OSM does not establish historical occupancy")
            .add("No complete urban catalogue or original raster redistribution; selected proposal baseline evidence is retained; configured basemap snapshot rights are separately gated");
        var result=ReportDocument.envelope(mapper,content);result.set("product",mapper.valueToTree(product));UUID id=UUID.randomUUID();result.put("exportId",id.toString());access.audit(r.projectId(),auth,"GIS_RESEARCH_EXPORTED",id);return result;
    }
}

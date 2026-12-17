package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.*;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

/** Bounded read-only GIS views of exact authorized publications; no scientific algorithms. */
@RestController
class GisController {
    private final JdbcTemplate db;private final StudyController study;private final PublishedEvidence evidence;private final JobController jobs;
    GisController(JdbcTemplate db,StudyController study,PublishedEvidence evidence,JobController jobs) {this.db=db;this.study=study;this.evidence=evidence;this.jobs=jobs;}
    record Layer(String table,String id,String algorithm,int srid,String columns,String unit,String classification) {}
    static Layer layer(String kind) {
        return switch(kind) {
            case "thermal" -> new Layer("therma.tile_cell","cell_id","COG_PREPARE",32640,"value,null_reason,valid_fraction","degree_Celsius","OBSERVED");
            case "optical" -> new Layer("therma.tile_cell","cell_id","VEGETATION",32640,"value,null_reason,valid_fraction","unitless","OBSERVED");
            case "cover" -> new Layer("therma.vegetation_context_cell","cell_id","VEGETATION",32640,"class_fractions::text,null_reason,valid_fraction","fraction; 2021 historical context","MODELLED");
            case "persistence" -> new Layer("therma.hotspot_cell","cell_id","HOTSPOT_PERSISTENCE",32640,"persistence,median_anomaly_k,anomaly_iqr_k,valid_observations,valid_dates,null_reason,area_m2","fraction; anomaly kelvin","ASSOCIATED");
            case "hotspot" -> new Layer("therma.hotspot_component","component_id","HOTSPOT_PERSISTENCE",32640,"cell_ids::text,area_m2","square_metre","ASSOCIATED");
            case "building" -> new Layer("building","id","URBAN_OBJECTS",4326,BuildingMorphology.COLUMNS,"source-reported metres above local ground; mapped footprint square metres","OBSERVED");
            case "urban" -> new Layer("therma.urban_object","id","URBAN_OBJECTS",4326,"source_id,categories::text,tags::text,source_version,source_updated_at,timestamp_null_reason,source_sha256","mapped geometry; occupancy unknown","OBSERVED");
            default -> throw new DomainError(400,"Unknown published GIS layer");
        };
    }
    private AnalyticalProductPolicy.Source scope(UUID project,UUID aoi,UUID run,String kind,Authentication auth) {
        study.scope(project,aoi,auth);return evidence.source(project,aoi,run,layer(kind).algorithm());
    }
    private void tileScope(UUID project,UUID aoi,UUID run,String kind,Authentication auth) {
        study.scope(project,aoi,auth);
        if(db.queryForObject("SELECT count(*) FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id JOIN control.project p ON p.id=r.project_id WHERE r.id=? AND r.project_id=? AND r.aoi_version_id=? AND r.algorithm_id=? AND j.state='SUCCEEDED' AND p.data_mode='REAL'",Integer.class,run,project,aoi,layer(kind).algorithm())!=1) throw new DomainError(404,"Exact published REAL layer unavailable");
    }
    private String from(Layer l) {
        if (l.table().equals("building")) return BuildingMorphology.from(true);
        if (l.table().equals("therma.vegetation_context_cell")) return "(SELECT v.*,t.geom FROM therma.vegetation_context_cell v JOIN therma.tile_cell t USING(project_id,run_id,cell_id)) o";
        return l.table()+" o";
    }
    private void category(String value) {
        if (!Set.of("","BUILDING","SCHOOL","HOSPITAL","BUS_STOP","PARK","PEDESTRIAN_PATH","ROAD","OTHER").contains(value)) throw new DomainError(400,"Unsupported mapped category");
    }
    static double[] bounds(String value) {
        try {
            if(value.length()>100) throw new IllegalArgumentException();
            var b=Arrays.stream(value.split(",")).mapToDouble(Double::parseDouble).toArray();
            if(b.length!=4 || Arrays.stream(b).anyMatch(v->!Double.isFinite(v)) || b[0]<-180 || b[2]>180 || b[1]<-85 || b[3]>85 || b[0]>=b[2] || b[1]>=b[3]) throw new IllegalArgumentException();
            return b;
        } catch(Exception e) {throw new DomainError(400,"Geographic bounds require west,south,east,north in WGS84");}
    }
    record Query(UUID projectId,UUID aoiVersionId,UUID catalogueRunId,JsonNode geometry,int radiusMeters,String category) {}
    @PostMapping("/api/v1/gis/query") @Transactional(readOnly=true,timeout=5)
    Map<String,Object> query(@RequestBody Query q,Authentication auth) {
        if(q.projectId()==null || q.aoiVersionId()==null) throw new DomainError(422,"Exact study required");
        study.scope(q.projectId(),q.aoiVersionId(),auth);QueryGeometry.validate(q.geometry(),q.radiusMeters());category(q.category()==null?"":q.category());
        String region="WITH g AS (SELECT ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(?),4326),32640) geom), r AS (SELECT CASE WHEN ?>0 THEN ST_Buffer(g.geom,?) ELSE g.geom END geom,ST_Transform(a.geom,32640) aoi FROM g JOIN control.aoi_version a ON a.id=? AND a.project_id=?) ";
        Object[] args={q.geometry().toString(),q.radiusMeters(),q.radiusMeters(),q.aoiVersionId(),q.projectId()};
        var valid=db.queryForMap(region+"SELECT ST_IsValid(geom) valid,ST_IsEmpty(geom) empty,ST_Area(geom) area,ST_Length(geom) length,ST_CoveredBy(geom,ST_Buffer(aoi,5000)) nearby FROM r",args);
        if(!Boolean.TRUE.equals(valid.get("valid")) || Boolean.TRUE.equals(valid.get("empty")) || !Boolean.TRUE.equals(valid.get("nearby")) || ((Number)valid.get("area")).doubleValue()>25000000 || ((Number)valid.get("length")).doubleValue()>100000) throw new DomainError(422,"Valid temporary query must be within5km of study, at most25km²/100km; approved AOI is unchanged");
        var result=db.queryForMap(region+"SELECT ST_AsGeoJSON(ST_Transform(geom,4326),9) requested,ST_AsGeoJSON(ST_Transform(ST_Intersection(geom,aoi),4326),9) supported,ST_Area(geom) AS \"areaM2\",CASE WHEN ST_Dimension(geom)=2 THEN ST_Perimeter(geom) ELSE ST_Length(geom) END AS \"lengthM\",ST_Area(ST_Intersection(geom,aoi))/NULLIF(ST_Area(geom),0) coverage FROM r",args);
        for(String key:List.of("requested","supported")) result.put(key,jobs.parse((String)result.get(key)));
        result.put("coverageNullReason",result.get("coverage")==null?"AREA_FRACTION_UNDEFINED_FOR_POINT_OR_LINE":null);
        result.put("classification","TEMPORARY_QUERY; geometry only; not an approved AOI or analytical effect");result.put("crs","EPSG:32640");
        if(q.catalogueRunId()!=null) {
            evidence.source(q.projectId(),q.aoiVersionId(),q.catalogueRunId(),"URBAN_OBJECTS");
            var all=new ArrayList<Object>(Arrays.asList(args));all.add(q.projectId());all.add(q.catalogueRunId());String cat=q.category()==null?"":q.category();all.add(cat);all.add(cat);
            var items=db.queryForList(region+"SELECT id::text,source_id FROM therma.urban_object o CROSS JOIN r WHERE o.project_id=? AND o.run_id=? AND (?='' OR categories ?? ?) AND ST_Intersects(o.geom,ST_Transform(ST_Intersection(r.geom,r.aoi),4326)) ORDER BY id LIMIT 101",all.toArray());
            result.put("truncated",items.size()>100);result.put("items",items.subList(0,Math.min(100,items.size())));
        }else {result.put("items",List.of());result.put("objectsNullReason","NO_CATALOGUE_SELECTED");}
        return result;
    }
    @GetMapping("/api/v1/gis/tiles/{kind}/{z}/{x}/{y}") @Transactional(readOnly=true,timeout=5)
    ResponseEntity<byte[]> tile(@PathVariable String kind,@PathVariable int z,@PathVariable int x,@PathVariable int y,
        @RequestParam UUID projectId,@RequestParam UUID aoiVersionId,@RequestParam UUID runId,@RequestParam(defaultValue="") String category,Authentication auth) {
        var l=layer(kind);tileScope(projectId,aoiVersionId,runId,kind,auth);TileController.coordinates(z,x,y);category(category);
        String filter=kind.equals("urban")?" AND (?='' OR categories ?? ?)":"";
        List<Object> args=new ArrayList<>(List.of(z,x,y,projectId,runId));if(kind.equals("urban")) args.addAll(List.of(category,category));
        String extra=kind.equals("building")?",source_id,height_m,height_class,base_m,extrudable,extrusion_null_reason":kind.equals("urban")?",source_id,categories::text AS categories":kind.equals("persistence")?",persistence,null_reason":kind.equals("cover")?",class_fractions::text AS class_fractions,(SELECT key FROM jsonb_each_text(class_fractions) ORDER BY value::double precision DESC,key LIMIT 1) dominant_class":kind.equals("hotspot")?",area_m2":",value,null_reason,valid_fraction";
        byte[] data=db.queryForObject("WITH b AS (SELECT ST_TileEnvelope(?,?,?) geom), f AS (SELECT "+l.id()+"::text id"+extra+
            ",ST_AsMVTGeom(ST_Transform(o.geom,3857),b.geom,4096,64,true) geom FROM "+from(l)+" CROSS JOIN b WHERE project_id=? AND run_id=?"+filter+
            " AND o.geom && ST_Transform(ST_Expand(b.geom,ST_XMax(b.geom)-ST_XMin(b.geom)),"+l.srid()+") AND ST_Intersects(ST_Transform(o.geom,3857),b.geom) ORDER BY "+l.id()+" LIMIT 2000) SELECT ST_AsMVT(f,'features',4096,'geom') FROM f",byte[].class,args.toArray());
        if (data!=null && data.length>2097152) throw new DomainError(413,"Tile exceeds2MiB; zoom in");
        return ResponseEntity.ok().contentType(MediaType.parseMediaType("application/vnd.mapbox-vector-tile")).header("Vary","Authorization").header("X-Therma-Feature-Limit","2000; zoom in for dense layers").body(data==null?new byte[0]:data);
    }
    @Transactional(readOnly=true,timeout=5)
    Map<String,Object> features(UUID projectId,UUID aoiVersionId,UUID runId,String kind,String id,String search,String category,String cursor,int limit,Authentication auth) {
        return features(projectId,aoiVersionId,runId,kind,id,search,category,cursor,limit,false,"",auth);
    }
    @GetMapping("/api/v1/gis/features") @Transactional(readOnly=true,timeout=5)
    Map<String,Object> features(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,@RequestParam UUID runId,@RequestParam String kind,
        @RequestParam(defaultValue="") String id,@RequestParam(defaultValue="") String search,@RequestParam(defaultValue="") String category,
        @RequestParam(defaultValue="") String cursor,@RequestParam(defaultValue="25") int limit,
        @RequestParam(defaultValue="false") boolean withinStudy,@RequestParam(defaultValue="") String bounds,Authentication auth) {
        var l=layer(kind);var source=scope(projectId,aoiVersionId,runId,kind,auth);category(category);
        if (id.length()>100 || search.length()>100 || cursor.length()>100 || limit<1 || limit>100) throw new DomainError(400,"Bounded feature page required");
        List<Object> args=new ArrayList<>(List.of(projectId,runId,id,id,cursor));String filter="";
        if(kind.equals("urban") || kind.equals("building")) {filter=" AND (?='' OR categories ?? ?) AND (?='' OR strpos(lower(source_id||' '||tags::text),lower(?))>0)";args.addAll(List.of(category,category,search,search));}
        else {filter=" AND (?='' OR strpos("+l.id()+"::text,?)>0)";args.addAll(List.of(search,search));}
        if(withinStudy || !bounds.isEmpty()) {
            filter+=" AND ST_Intersects(o.geom,ST_Transform((SELECT geom FROM control.aoi_version WHERE id=? AND project_id=?),"+l.srid()+"))";
            args.addAll(List.of(aoiVersionId,projectId));
        }
        if(!bounds.isEmpty()) {
            var b=bounds(bounds);
            filter+=" AND ST_Intersects(o.geom,ST_Transform(ST_MakeEnvelope(?,?,?,?,4326),"+l.srid()+"))";
            for(double v:b) args.add(v);
        }
        args.add(limit+1);
        var rows=db.queryForList("SELECT "+l.id()+"::text id,"+l.columns()+",ST_AsGeoJSON(ST_Transform(geom,4326),9) geometry FROM "+from(l)+
            " WHERE project_id=? AND run_id=? AND (?='' OR "+l.id()+"::text=?) AND "+l.id()+"::text>?"+filter+" ORDER BY "+l.id()+" LIMIT ?",args.toArray());
        boolean more=rows.size()>limit;if(more) rows=rows.subList(0,limit);
        for(var row:rows) for(String field:List.of("geometry","categories","tags","cell_ids","class_fractions")) if(row.get(field) instanceof String value) row.put(field,jobs.parse(value));
        var result=new LinkedHashMap<String,Object>();result.put("items",rows);result.put("nextCursor",more?rows.getLast().get("id"):null);
        result.put("projectId",projectId);result.put("aoiVersionId",aoiVersionId);result.put("runId",runId);result.put("kind",kind);
        result.put("unit",l.unit());result.put("evidenceClass",l.classification());result.put("scientificStatus","EXPLORATORY");result.put("reviewStatus","PENDING");
        result.put("manifestSha256",source.manifestSha256());result.put("sourceSummary",source.manifest().path("result").path("summary"));
        result.put("limitations",List.of("Research only; independent validation NOT_PERFORMED", "LST is not air temperature or UTCI", "Mapped co-occurrence is not causation; current OSM is not historical occupancy", "WorldCover is 2021 historical context"));
        return result;
    }
    @GetMapping("/api/v1/gis/context-geometry") @Transactional(readOnly=true,timeout=5)
    Map<String,Object> context(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,@RequestParam UUID runId,@RequestParam String componentId,
        @RequestParam(defaultValue="100") int bufferMeters,Authentication auth) {
        scope(projectId,aoiVersionId,runId,"hotspot",auth);SpatialContextController.validate(bufferMeters,componentId,"",1);
        var rows=db.queryForList(SpatialContextController.REGION+"SELECT ST_AsGeoJSON(ST_Transform(geom,4326),9) requested,ST_AsGeoJSON(ST_Transform(covered,4326),9) supported,ST_Area(covered)/NULLIF(ST_Area(geom),0) coverage FROM clipped_region",bufferMeters,bufferMeters,aoiVersionId,projectId,runId,componentId);
        if(rows.isEmpty()) throw new DomainError(404,"Selected published component unavailable");
        var result=rows.getFirst();for(String key:List.of("requested","supported")) result.put(key,jobs.parse((String)result.get(key)));
        result.put("crs","EPSG:32640");result.put("bufferMeters",bufferMeters);result.put("limitations",SpatialContextController.CONTEXT_LIMITATIONS);return result;
    }
    @GetMapping("/api/v1/gis/statistics") @Transactional(readOnly=true,timeout=5)
    Map<String,Object> statistics(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,@RequestParam UUID runId,@RequestParam String kind,Authentication auth) {
        var l=layer(kind);scope(projectId,aoiVersionId,runId,kind,auth);
        if(!Set.of("thermal","optical","urban").contains(kind)) throw new DomainError(400,"Select thermal, optical or urban descriptive statistics");
        if(kind.equals("urban")) return Map.of("runId",runId,"unit","mapped object count; overlapping categories","items",db.queryForList("SELECT category,count(*) count FROM therma.urban_object CROSS JOIN LATERAL jsonb_array_elements_text(categories) category WHERE project_id=? AND run_id=? GROUP BY category ORDER BY category",projectId,runId));
        double low=kind.equals("thermal")?20:-1,high=kind.equals("thermal")?65:1;
        return Map.of("runId",runId,"unit",l.unit(),"domain",List.of(low,high),"summary",db.queryForMap("SELECT count(*) total,count(value) valid,min(value) minimum,max(value) maximum,avg(value) mean FROM therma.tile_cell WHERE project_id=? AND run_id=?",projectId,runId),
            "items",db.queryForList("SELECT width_bucket(value,?,?,9) bucket,count(*) count FROM therma.tile_cell WHERE project_id=? AND run_id=? AND value IS NOT NULL GROUP BY bucket ORDER BY bucket",low,high,projectId,runId));
    }
    @GetMapping("/api/v1/gis/extent") @Transactional(readOnly=true,timeout=5)
    Map<String,Object> extent(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,@RequestParam UUID runId,@RequestParam String kind,Authentication auth) {
        var l=layer(kind);tileScope(projectId,aoiVersionId,runId,kind,auth);
        String g=db.queryForObject("SELECT ST_AsGeoJSON(ST_Transform(ST_SetSRID(ST_Extent(geom)::geometry,"+l.srid()+"),4326),9) FROM "+from(l)+" WHERE project_id=? AND run_id=?",String.class,projectId,runId);
        var result=new LinkedHashMap<String,Object>();result.put("geometry",g==null?null:jobs.parse(g));result.put("nullReason",g==null?"NO_PUBLISHED_GEOMETRY":null);return result;
    }
}

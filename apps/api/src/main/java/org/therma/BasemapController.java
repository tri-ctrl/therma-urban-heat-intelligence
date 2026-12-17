package org.therma;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
class BasemapController {
    private final JdbcTemplate db;private final ProjectAccess access;private final JobController jobs;private final Set<String> hosts;
    BasemapController(JdbcTemplate db,ProjectAccess access,JobController jobs,@Value("${therma.basemaps.allowed-hosts:}") String allowed) {
        this.db=db;this.access=access;this.jobs=jobs;hosts=new HashSet<>();
        for (String host:allowed.split(",")) if (!host.isBlank()) hosts.add(host.trim().toLowerCase(Locale.ROOT));
    }
    @GetMapping("/api/v1/gis/basemaps")
    Map<String,Object> list(@RequestParam UUID projectId,Authentication auth) {
        access.membership(projectId,auth,false);List<Object> items=new ArrayList<>();
        for (String theme:List.of("light","dark")) items.add(Map.of("id","offline-"+theme,"name","Local "+theme,"kind","BACKGROUND","category",theme,
            "color",theme.equals("light")?"#eef3ec":"#192b29","attribution","THERMA local background · no external tiles","license","Local display","rightsConfirmed",true));
        for (String value:db.queryForList("SELECT configuration::text FROM therma.project_basemap WHERE project_id=? ORDER BY id LIMIT 32",String.class,projectId)) {
            var config=jobs.parse(value);BasemapPolicy.validate(config,hosts);items.add(config);
        }
        return Map.of("items",items,"externalHostsConfigured",!hosts.isEmpty());
    }
    @PutMapping("/api/v1/gis/basemaps/{id}") @Transactional
    @org.springframework.security.access.prepost.PreAuthorize("hasRole('admin')")
    JsonNode save(@PathVariable String id,@RequestParam UUID projectId,@RequestBody JsonNode config,Authentication auth) {
        access.membership(projectId,auth,true);BasemapPolicy.validate(config,hosts);
        if (!id.equals(config.path("id").asText())) throw new DomainError(422,"Basemap ID mismatch");
        db.queryForObject("SELECT id FROM control.project WHERE id=? FOR NO KEY UPDATE",UUID.class,projectId);
        if (db.queryForObject("SELECT count(*) FROM therma.project_basemap WHERE project_id=? AND id<>?",Integer.class,projectId,id)>=32) throw new DomainError(422,"At most32configured basemaps per project");
        db.update("INSERT INTO therma.project_basemap(project_id,id,configuration,updated_by) VALUES (?,?,?::jsonb,?) ON CONFLICT(project_id,id) DO UPDATE SET configuration=EXCLUDED.configuration,updated_by=EXCLUDED.updated_by,updated_at=now()",projectId,id,config.toString(),access.subject(auth));
        access.audit(projectId,auth,"BASEMAP_CONFIGURED",projectId);return config;
    }
}

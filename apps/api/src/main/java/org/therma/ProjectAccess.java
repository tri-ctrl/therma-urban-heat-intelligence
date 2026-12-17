package org.therma;

import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.stereotype.Service;

/** Shared authorization for every control-plane resource scoped to a project. */
@Service
class ProjectAccess {
    private final JdbcTemplate db;
    ProjectAccess(JdbcTemplate db) { this.db = db; }
    String subject(Authentication auth) { return ((JwtAuthenticationToken) auth).getToken().getSubject(); }
    void identityWriter(Authentication auth) {
        if (auth.getAuthorities().stream().noneMatch(a -> List.of("ROLE_admin", "ROLE_planner", "ROLE_analyst").contains(a.getAuthority())))
            throw new DomainError(403, "A planner, analyst or admin role is required");
    }
    String membership(UUID project, Authentication auth, boolean write) {
        List<String> roles = db.queryForList("SELECT role FROM control.project_member WHERE project_id=? AND subject=?", String.class, project, subject(auth));
        if (roles.isEmpty()) throw new DomainError(404, "Project not found");
        if (write) { identityWriter(auth); if (roles.getFirst().equals("reviewer")) throw new DomainError(403, "Project write access required"); }
        return roles.getFirst();
    }
    void lock(UUID project) { db.queryForObject("SELECT id FROM control.project WHERE id=? FOR UPDATE", UUID.class, project); }
    void audit(UUID project, Authentication auth, String action, UUID resource) {
        db.update("INSERT INTO control.audit_event(project_id,actor,action,resource_id) VALUES (?,?,?,?)", project, subject(auth), action, resource);
    }
}

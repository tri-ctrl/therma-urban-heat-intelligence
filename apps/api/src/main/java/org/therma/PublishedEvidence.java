package org.therma;

import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Reads immutable successful run manifests with exact project/AOI scope. */
@Component
class PublishedEvidence {
    private final JdbcTemplate db;
    private final JobController jobs;
    PublishedEvidence(JdbcTemplate db, JobController jobs) {this.db=db;this.jobs=jobs;}
    AnalyticalProductPolicy.Source source(UUID project, UUID aoi, UUID run, String algorithm) {
        var rows=db.queryForList("""
            SELECT m.manifest::text,m.sha256 FROM control.analysis_run r
            JOIN control.job j ON j.run_id=r.id JOIN control.run_artifact m ON m.run_id=r.id
            JOIN control.project p ON p.id=r.project_id
            WHERE r.project_id=? AND r.aoi_version_id=? AND r.id=? AND r.algorithm_id=?
              AND p.data_mode='REAL' AND j.state='SUCCEEDED'
            """,project,aoi,run,algorithm);
        if (rows.size()!=1) throw new DomainError(404,"Published input for exact REAL project and AOI not found");
        return new AnalyticalProductPolicy.Source(run,(String)rows.getFirst().get("sha256"),jobs.parse((String)rows.getFirst().get("manifest")));
    }
}

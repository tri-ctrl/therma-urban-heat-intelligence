package org.therma;

import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.*;
import org.springframework.web.bind.annotation.*;

/** Bounded authorized publication inventory. No cache or implicit source substitution. */
@RestController
class StudyController {
    private final JdbcTemplate db;
    private final ProjectAccess access;
    private final TileController tiles;
    private final VegetationController vegetation;
    private final HotspotController hotspots;
    private final UrbanObjectController urban;
    StudyController(JdbcTemplate db,ProjectAccess access,TileController tiles,VegetationController vegetation,
        HotspotController hotspots,UrbanObjectController urban) {
        this.db=db;this.access=access;this.tiles=tiles;this.vegetation=vegetation;this.hotspots=hotspots;this.urban=urban;
    }
    void scope(UUID project,UUID aoi,Authentication auth) {
        access.membership(project,auth,false);
        if (db.queryForObject("SELECT count(*) FROM control.aoi_version v JOIN control.aoi a ON a.id=v.aoi_id WHERE v.id=? AND v.project_id=? AND NOT a.archived",Integer.class,aoi,project)!=1)
            throw new DomainError(404,"Active AOI version for this project not found");
    }
    @GetMapping("/api/v1/study/snapshot")
    @Transactional(readOnly=true,timeout=10,isolation=Isolation.REPEATABLE_READ)
    Map<String,Object> snapshot(@RequestParam UUID projectId,@RequestParam UUID aoiVersionId,Authentication auth) {
        scope(projectId,aoiVersionId,auth);
        var result=new LinkedHashMap<String,Object>();
        result.put("schemaVersion","1.0.0");result.put("projectId",projectId);result.put("aoiVersionId",aoiVersionId);
        result.put("thermal",tiles.layers(projectId,aoiVersionId,auth).get("items"));
        result.put("vegetation",vegetation.layers(projectId,aoiVersionId,auth).get("items"));
        result.put("hotspots",hotspots.layers(projectId,aoiVersionId,auth).get("items"));
        result.put("catalogues",urban.catalogues(projectId,aoiVersionId,auth).get("items"));
        result.put("acquisitions",db.queryForList("""
            SELECT provider,count(DISTINCT item_id) AS "itemCount" FROM therma.acquired_asset
            WHERE project_id=? AND run_id IN (SELECT id FROM control.analysis_run WHERE aoi_version_id=?)
            GROUP BY provider ORDER BY provider
            """,projectId,aoiVersionId));
        result.put("approvedStudy",db.queryForList("SELECT study::text FROM therma.study_approval WHERE aoi_version_id=?",String.class,aoiVersionId));
        result.put("scientificStatus","EXPLORATORY");result.put("comparabilityStatus","DRAFT");
        result.put("independentValidation","NOT_PERFORMED");result.put("scientificallyAcceptedObservationCount",null);
        result.put("acceptedCountNullReason","SCIENTIFIC_ACQUISITION_REVIEW_NOT_APPROVED");
        result.put("release","RESEARCH_ONLY");
        return result;
    }
}

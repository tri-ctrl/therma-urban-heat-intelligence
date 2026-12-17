package org.therma;

/** One versioned SQL definition shared by inspection, MVT and equal-area summaries. */
final class BuildingMorphology {
    static final String VERSION="1.0.0";
    static final String COLUMNS="source_id,categories::text,tags::text,source_version,source_updated_at,timestamp_null_reason,source_sha256,height_m,height_class,height_null_reason,levels,base_m,extrudable,extrusion_null_reason,footprint_area_m2";
    private BuildingMorphology() {}
    static String metres(String key) {
        // OSM heights are relative to local ground. Never read ele, levels, DSM or DTM as height.
        String v="lower(trim(tags->>'"+key+"'))";
        return "CASE WHEN length("+v+")<=20 AND "+v+" ~ '^[0-9]+([.][0-9]+)?( ?(m|ft))?$' THEN regexp_replace("+v+",' ?(m|ft)$','')::double precision * CASE WHEN "+v+" ~ 'ft$' THEN 0.3048 ELSE 1 END END";
    }
    static String from(boolean buildingsOnly) {
        return """
            (WITH raw AS (SELECT o.*,
            """+metres("height")+" reported_height,"+metres("min_height")+" reported_base,"+"""
            CASE WHEN length(tags->>'building:levels')<=8 AND tags->>'building:levels' ~ '^[0-9]+([.][0-9]+)?$'
                 THEN (tags->>'building:levels')::double precision END reported_levels,
            CASE WHEN length(tags->>'building:min_level')<=8 AND tags->>'building:min_level' ~ '^[0-9]+([.][0-9]+)?$'
                 THEN (tags->>'building:min_level')::double precision END min_level
            FROM therma.urban_object o
            """+(buildingsOnly?" WHERE categories ?? 'BUILDING' AND ST_Dimension(geom)=2 AND ST_IsValid(geom) AND NOT ST_IsEmpty(geom)":"")+"""
            ), h AS (SELECT raw.*,
            CASE WHEN categories ?? 'BUILDING' AND ST_Dimension(geom)=2 AND reported_height>0 AND reported_height<=1000 THEN reported_height END height_m,
            CASE WHEN reported_levels>=0 AND reported_levels<=250 THEN reported_levels END levels,
            CASE WHEN tags ?? 'min_height' THEN CASE WHEN reported_base>=0 AND reported_base<=1000 THEN reported_base END
                 WHEN NOT tags ?? 'building:min_level' OR min_level=0 THEN 0.0 END base_m
            FROM raw)
            SELECT h.*,
            CASE WHEN height_m IS NULL THEN 'UNKNOWN'
                 WHEN concat_ws(' ',tags->>'source:height',tags->>'height:source') ~* '(model|estimat)' THEN 'SOURCE_MODELLED_HEIGHT'
                 ELSE 'EXPLICIT_SOURCE_HEIGHT' END height_class,
            CASE WHEN height_m IS NOT NULL THEN NULL WHEN reported_levels IS NOT NULL THEN 'HEIGHT_UNKNOWN_LEVELS_NOT_CONVERTED'
                 WHEN tags ?? 'height' THEN 'INVALID_OR_UNSUPPORTED_SOURCE_HEIGHT' ELSE 'SOURCE_HEIGHT_MISSING' END height_null_reason,
            COALESCE(height_m>base_m AND base_m>=0,false) extrudable,
            CASE WHEN height_m IS NULL THEN 'HEIGHT_UNKNOWN' WHEN base_m IS NULL THEN 'EXPLICIT_BASE_HEIGHT_REQUIRED'
                 WHEN base_m>=height_m THEN 'BASE_NOT_BELOW_TOP' END extrusion_null_reason,
            CASE WHEN ST_Dimension(geom)=2 THEN ST_Area(ST_Transform(geom,6933)) END footprint_area_m2
            FROM h) o
            """;
    }
}

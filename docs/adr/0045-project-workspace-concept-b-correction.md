# ADR 0045 — Correct the Concept B project management surface

Date: 2026-12-11. Status: accepted under the owner's targeted frontend request.

The owner rejected the existing project page. ADR0044's prior visual acceptance
does not establish that this page is correct. Fresh production Chrome inspection
found an incomplete integration: ProjectWorkspace retains the old connection form,
a 65dvh drawer limit and an unpopulated second grid column. Tokens and local fonts
are present; routing selects the expected component and served asset names match
the existing build. This is a frontend layout defect, not a stale asset incident.

Use the approved Concept B light/teal surfaces, compact controls, typography and
hierarchy for a project library and selected-project studies. Use actual authorized
project metadata only. Keep bounded pagination and explicitly describe local search
as searching loaded projects. Put create and boundary editing controls in existing
native disclosures; avoid forcing a GIS panel into project management. Preserve
the existing selected-AOI transition to StudyWorkspace and its persistent map,
WorkspaceLayout, panels, toolbar and timeline. Reuse AppHeader, StatusNotice and
WorkspaceMap. Scope CSS to project management, retaining the shared tokens and
the accepted login theme unchanged.

Build only web and verify the actual deployment sequentially at 1440, 1024 and
390 px. Retain unique before/after screenshots and exact commands. No backend,
scientific, dependency, credential, configuration, migration, volume or archive
changes, no TH-032 reacceptance, commit or publication. Stop after this correction.

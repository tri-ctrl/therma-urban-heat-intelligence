import type { InterventionOrigin, InterventionType } from './intervention';
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken, identity } from './identity';
import { preferenceKey, readPreferences, writePreferences, selectionReferences } from './mapPreferences';
export type Snapshot = import('openapi-typescript-helpers').Readable<components['schemas']['StudySnapshot']>;
export type Analysis = import('openapi-typescript-helpers').Readable<components['schemas']['StudyAnalysis']>;
export type StudyMode = 'Explore' | 'Understand' | 'Act' | 'Impact' | 'Data & Science';
export type StudySelection = { thermal: string; optical: string; hotspot: string; catalogue: string; component: string; object: string; proposal: string };
export type FacilityReference = { id: string; runId: string };
export function addFacilitySelection(current: FacilityReference[], value: FacilityReference) {
  if (current.some(f => f.id === value.id && f.runId === value.runId) || current.length >= 5) return current;
  return [...current, value];
}
export const emptySelection: StudySelection = { thermal: '', optical: '', hotspot: '', catalogue: '', component: '', object: '', proposal: '' };
export type CanvasState = { drawing: boolean; dirty: boolean; vertices: [number, number][]; onVertex: (point: [number, number]) => void; baselineGeometry?: components['schemas']['UrbanObjectGeometry']; proposalGeometry: components['schemas']['Geometry'] | null; previousGeometry?: components['schemas']['Geometry'] | null };
// Unsaved input is kept only in this mounted authorized study, never browser storage.
export type ProposalDraft = {
  key: string; selectionKey: string; versionId: string;
  candidate: components['schemas']['ScreeningCandidate']; geometry: string;
  parameters: components['schemas']['ScenarioParameters']; vertices: [number, number][];
  drawing: boolean; dirty: boolean;
};
export type InterventionDraft = Omit<ProposalDraft, 'candidate'> & { type: InterventionType; origin: InterventionOrigin | null;
  simulation?: components['schemas']['InterventionSimulationDefinition'] };
export function proposalSelectionKey(s: { projectId: string; aoiVersionId: string; hotspotRunId: string | null; catalogueRunId: string | null; componentId: string | null; lstRunId: string | null; vegetationRunId: string | null; bufferMeters: number }) {
  return JSON.stringify([s.projectId, s.aoiVersionId, s.hotspotRunId, s.catalogueRunId, s.componentId, s.lstRunId, s.vegetationRunId, s.bufferMeters]);
}
type Study = {
  facilities: FacilityReference[]; addFacility: (value: FacilityReference) => void; removeFacility: (id: string) => void; clearFacilities: () => void;
  proposalDraft: ProposalDraft | null; setProposalDraft: React.Dispatch<React.SetStateAction<ProposalDraft | null>>;
  interventionDraft: InterventionDraft | null; setInterventionDraft: React.Dispatch<React.SetStateAction<InterventionDraft | null>>;
  canvas: CanvasState | null; setCanvas: React.Dispatch<React.SetStateAction<CanvasState | null>>;
  restoredProposal: components['schemas']['ScenarioVersion'] | null; setRestoredProposal: React.Dispatch<React.SetStateAction<components['schemas']['ScenarioVersion'] | null>>;
  proposalRevision: number; setProposalRevision: React.Dispatch<React.SetStateAction<number>>;
  projectId: string; aoiVersionId: string; snapshot: Snapshot | null; loading: boolean; error: string;
  selection: StudySelection; select: (patch: Partial<StudySelection>) => void;
  analysis: { key: string; data: Analysis; at: number } | null; cacheAnalysis: (key: string, data: Analysis) => void;
  mode: StudyMode; setMode: (value: StudyMode) => void; question: number; setQuestion: (value: number) => void;
  buffer: 0 | 100 | 300 | 500; setBuffer: (value: 0 | 100 | 300 | 500) => void; refresh: () => void;
};
const Context = createContext<Study | null>(null);
export function useOptionalStudy() { return useContext(Context); }
export function useStudy() { const value = useContext(Context); if (!value) throw new Error('Study context required'); return value; }
export function StudyProvider({ projectId, aoiVersionId, children }: { projectId: string; aoiVersionId: string; children: React.ReactNode }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const storageKey = `therma:study:v3:${identity.subject}:${projectId}:${aoiVersionId}`;
  const mapKey = preferenceKey(identity.subject, projectId, aoiVersionId);
  const [proposalDraft, setProposalDraft] = useState<ProposalDraft | null>(null);
  const [interventionDraft, setInterventionDraft] = useState<InterventionDraft | null>(null);
  const [canvas, setCanvas] = useState<CanvasState | null>(null);
  const [restoredProposal, setRestoredProposal] = useState<components['schemas']['ScenarioVersion'] | null>(null);
  const [proposalRevision, setProposalRevision] = useState(0);
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [selection, setSelection] = useState<StudySelection>(emptySelection);
  const [facilityState, setFacilityState] = useState<{ scope: string; items: FacilityReference[] }>({ scope: '', items: [] });
  const facilityScope = JSON.stringify([projectId, aoiVersionId, selection.catalogue]);
  const facilities = facilityState.scope === facilityScope ? facilityState.items : [];
  const addFacility = (value: FacilityReference) => {
    if (value.runId !== selection.catalogue) return;
    setFacilityState(current => ({ scope: facilityScope, items: addFacilitySelection(current.scope === facilityScope ? current.items : [], value) }));
  };
  const removeFacility = (id: string) => setFacilityState(current => ({ scope: facilityScope, items: current.scope === facilityScope ? current.items.filter(f => f.id !== id) : [] }));
  const clearFacilities = () => setFacilityState({ scope: facilityScope, items: [] });
  useEffect(() => { setFacilityState({ scope: facilityScope, items: [] }); }, [facilityScope]);
  const [analysis, setAnalysis] = useState<{ key: string; data: Analysis; at: number } | null>(null);
  const cacheAnalysis = useCallback((key: string, data: Analysis) => setAnalysis({ key, data, at: Date.now() }), []);
  const [mode, setMode] = useState<StudyMode>('Explore');
  const [question, setQuestion] = useState(0);
  const [buffer, setBuffer] = useState<0 | 100 | 300 | 500>(100);
  const [loading, setLoading] = useState(true); const [error, setError] = useState(''); const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController(); setLoading(true); setError('');
    void api.GET('/study/snapshot', { signal: controller.signal, params: { query: { projectId, aoiVersionId } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Study inventory unavailable. Retry study loading.');
      if (controller.signal.aborted) return;
      setSnapshot(r.data);
      let saved: Partial<StudySelection> = readPreferences(mapKey).selection ?? {};
      try { saved = { ...saved, ...selectionReferences(JSON.parse(sessionStorage.getItem(storageKey) ?? '{}')) }; } catch { /* In-memory choices remain available. */ }
      setSelection(current => {
        const chosen = { ...emptySelection, ...saved, ...Object.fromEntries(Object.entries(current).filter(([, value]) => value !== '')) } as StudySelection;
        for (const [key, list] of [['thermal', r.data!.thermal], ['optical', r.data!.vegetation], ['hotspot', r.data!.hotspots], ['catalogue', r.data!.catalogues]] as const) {
          // Only a never-chosen source receives a default. A stale explicit ID remains visible.
          if (!(key in saved) && !current[key]) chosen[key] = list[0]?.runId ?? '';
        }
        return chosen;
      });
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [api, projectId, aoiVersionId, revision, storageKey, mapKey]);
  const select = (patch: Partial<StudySelection>) => setSelection(current => {
    const next = { ...current, ...patch };
    if (patch.hotspot !== undefined && patch.hotspot !== current.hotspot) next.component = '';
    if (patch.catalogue !== undefined && patch.catalogue !== current.catalogue) next.object = '';
    try { sessionStorage.setItem(storageKey, JSON.stringify(next)); } catch { /* State remains in memory. */ }
    writePreferences(mapKey, { selection: next });
    return next;
  });
  return <Context value={{ facilities, addFacility, removeFacility, clearFacilities, projectId, aoiVersionId, snapshot, loading, error, selection, select, analysis, cacheAnalysis, mode, setMode, question, setQuestion, buffer, setBuffer, canvas, setCanvas, proposalDraft, setProposalDraft, interventionDraft, setInterventionDraft, restoredProposal, setRestoredProposal, proposalRevision, setProposalRevision, refresh: () => setRevision(n => n + 1) }}>{children}</Context>;
}

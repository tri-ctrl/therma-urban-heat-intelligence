/** Explicit design fixtures, transcribed from the approved synthetic prototype. */
export const areas = [
  { id: 'residential', name: 'Residential neighbourhood', lst: 46.8, vegetation: 18, shade: 22, population: 3200, impervious: 65,
    objects: ['Residential buildings', 'School playground', 'Bus stops'],
    actions: ['Shade school playgrounds', 'Assess suitable street trees', 'Improve shaded walking routes'] },
  { id: 'commercial', name: 'Commercial district', lst: 52.1, vegetation: 6, shade: 9, population: 1800, impervious: 86,
    objects: ['Commercial buildings', 'Exposed parking', 'Pedestrian corridor'],
    actions: ['Assess parking shade canopies', 'Shade pedestrian corridors', 'Assess cool roofs'] },
  { id: 'park', name: 'Public park', lst: 36.4, vegetation: 62, shade: 58, population: 600, impervious: 21,
    objects: ['Public park', 'Walking paths', 'Recreation spaces'],
    actions: ['Shade exposed paths', 'Assess water-efficient landscaping', 'Provide shaded resting areas'] },
] as const;
export type Area = (typeof areas)[number];
export const questions = [
  ['Why is it hot?', 'Understand associations'],
  ['Who is affected?', 'People & places'],
  ['What can we change?', 'Explore solutions'],
  ['What if we intervene?', 'Design scenarios'],
  ['Where should we invest first?', 'Prioritize action'],
  ['Did the intervention work?', 'Measure outcomes'],
] as const;
export const views = ['Explore', 'Understand', 'Act', 'Impact', 'Data & Science'] as const;
export const layers = ['Heat', 'Vegetation', 'Shade', 'Objects'] as const;
export type WorkspaceState = {
  schemaVersion: 1; dataMode: 'SYNTHETIC'; areaId: Area['id']; question: number;
  layer: (typeof layers)[number]; view: (typeof views)[number]; expert: boolean;
};
export const storageKey = 'therma:synthetic:workspace:v1';
export const defaultState: WorkspaceState = {
  schemaVersion: 1, dataMode: 'SYNTHETIC', areaId: 'commercial', question: 0,
  layer: 'Heat', view: 'Explore', expert: false,
};
export function readWorkspace(): WorkspaceState {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) ?? 'null');
    if (saved?.schemaVersion === 1 && saved.dataMode === 'SYNTHETIC'
      && areas.some(area => area.id === saved.areaId) && Number.isInteger(saved.question)
      && saved.question >= 0 && saved.question < questions.length && layers.includes(saved.layer)
      && views.includes(saved.view) && typeof saved.expert === 'boolean') return saved;
  } catch { /* Storage can be unavailable or contain an interrupted write. */ }
  return { ...defaultState };
}

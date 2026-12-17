import type { components } from './api/generated';

export type InterventionVersion = components['schemas']['InterventionScenarioVersion'];
export type InterventionType = components['schemas']['InterventionType'];
export type InterventionOrigin = components['schemas']['InterventionOrigin'];
export const interventionLabels: Record<InterventionType, string> = {
  SHADE_STRUCTURE: 'Shade structure',
  TREE_PLANTING: 'Tree planting',
  COOL_SURFACE: 'Cool surface',
};

export function isInterventionVersion(version: components['schemas']['ScenarioVersion'] | null | undefined): version is InterventionVersion {
  return !!version && 'interventionType' in version.definition;
}

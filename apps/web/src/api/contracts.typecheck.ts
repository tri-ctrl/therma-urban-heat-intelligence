import type { components } from './generated';

// Compile-time contract regressions; these are not scientific observations.
type IsFinding<T extends components['schemas']['Finding']> = T;
type IsPosition<T extends components['schemas']['Position']> = T;
type IsProjectRequest<T extends components['schemas']['ProjectRequest']> = T;

type UnavailableWithReason = IsFinding<{
  type: 'OBSERVED'; title: 'Surface temperature'; value: null;
  unit: 'degC'; evidenceIds: []; missingReason: 'No approved observations';
}>;
type NegativeAnomaly = IsFinding<{
  type: 'OBSERVED'; title: 'Matched anomaly'; value: -2.5;
  unit: 'K'; evidenceIds: ['11111111-1111-4111-8111-111111111111']; missingReason: null;
}>;
// @ts-expect-error An unavailable value requires a missing reason.
type MissingReasonRejected = IsFinding<{ type: 'OBSERVED'; title: 'Unavailable'; value: null; unit: 'K'; evidenceIds: [] }>;
// @ts-expect-error Validation is a separate review status, not a finding type.
type ValidationTypeRejected = IsFinding<{ type: 'VALIDATED'; title: 'Invalid'; value: 0; unit: 'K'; evidenceIds: []; missingReason: null }>;
// @ts-expect-error Geometry positions at the boundary contain exactly longitude and latitude.
type AltitudeRejected = IsPosition<[54, 24, 10]>;
// @ts-expect-error Data mode must be explicitly selected when creating a project.
type MissingModeRejected = IsProjectRequest<{ name: 'Synthetic contract test' }>;

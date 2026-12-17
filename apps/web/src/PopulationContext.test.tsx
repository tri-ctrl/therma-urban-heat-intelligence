/** Explicit SYNTHETIC UI fixtures; these assertions do not validate population data. */
import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PopulationPanel, type PopulationDataset } from './PopulationContext';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token', identity: { subject: 'SYNTHETIC' } }));
vi.mock('./StudyContext', () => ({ useStudy: () => ({ projectId: 'SYNTHETIC-project', aoiVersionId: 'SYNTHETIC-aoi', buffer: 300, selection: { thermal: 'SYNTHETIC-thermal', optical: '', catalogue: 'SYNTHETIC-catalogue' } }) }));
afterEach(() => vi.unstubAllGlobals());
const dataset: PopulationDataset = { runId: 'SYNTHETIC-source', manifestSha256: 'a'.repeat(64), product: { productName: 'SYNTHETIC fixture for WorldPop labels', referenceYear: 2020, nativeResolution: '3 arc seconds', attribution: 'SYNTHETIC fixture', license: 'CC BY / ODbL applicability unresolved', sourceUrl: 'https://hub.worldpop.org/geodata/summary?id=6514', restrictionReason: 'SYNTHETIC restriction', exportAllowed: false }, summary: { validCoverageFraction: .92, analysisResolution: 'Native cells' } };
const result = { dataMode: 'SYNTHETIC', estimatedPopulationOnValidSupport: 0, residentialPopulationProxy: null, knownContribution: 0, nullReason: 'MISSING_SOURCE_COUNTS', validCoverageFraction: .5, validAreaM2: 10000, noDataAreaM2: 10000, aoiCoverageFraction: 1, densityPerKm2ValidSupport: 0, sourceProduct: dataset.product, thermalOverlap: null, thermalSource: null };
it('distinguishes valid zero contribution from missing total and discloses source dates and rights', async () => {
  vi.stubGlobal('fetch',vi.fn(async () => new Response(JSON.stringify(result),{headers:{'Content-Type':'application/json'}})));
  render(<PopulationPanel dataset={dataset} choice={null} temporary={null} onOverlap={() => {}} />);
  expect(await screen.findByText('Unavailable · MISSING_SOURCE_COUNTS')).toBeVisible();
  expect(screen.getAllByText('0', { selector: 'dd' }).length).toBeGreaterThan(0);
  expect(screen.getByText(/WorldPop 2020 and the selected later LST/)).toBeVisible();
  expect(screen.getByText(/downloads, affected map exports and external distribution are disabled/)).toBeVisible();
});
it('uses exact selected facility and context buffer and aborts obsolete AOI read', async () => {
  const fetcher=vi.fn(async (_request: Request) => new Response(JSON.stringify({...result,facility:{source_id:'SYNTHETIC school'}}),{headers:{'Content-Type':'application/json'}}));vi.stubGlobal('fetch',fetcher);
  const overlap=vi.fn();render(<PopulationPanel dataset={dataset} choice={{kind:'urban',runId:'SYNTHETIC-catalogue',id:'SYNTHETIC-school'}} temporary={null} onOverlap={overlap} />);
  await screen.findByText('Unavailable · MISSING_SOURCE_COUNTS');
  await userEvent.selectOptions(screen.getByLabelText('Population analysis area'),'feature');
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  const request=fetcher.mock.calls.at(-1)![0] as unknown as Request;const body=await request.clone().json();
  expect(body).toMatchObject({objectId:'SYNTHETIC-school',catalogueRunId:'SYNTHETIC-catalogue',bufferMeters:300,populationRunId:'SYNTHETIC-source'});
  expect(await screen.findByText(/Source SYNTHETIC school/)).toBeVisible();
});
it('requires drawn polygon and never turns unsupported hotspot selection into exposure', async () => {
  vi.stubGlobal('fetch',vi.fn(async () => new Response(JSON.stringify(result),{headers:{'Content-Type':'application/json'}})));
  const overlap=vi.fn();render(<PopulationPanel dataset={dataset} choice={{kind:'hotspot',runId:'SYNTHETIC-hotspot',id:'SYNTHETIC'}} temporary={null} onOverlap={overlap} />);
  await screen.findByText('Unavailable · MISSING_SOURCE_COUNTS');
  await userEvent.selectOptions(screen.getByLabelText('Population analysis area'),'polygon');expect(await screen.findByRole('alert')).toHaveTextContent('Draw or enter a polygon');
  await userEvent.selectOptions(screen.getByLabelText('Population analysis area'),'feature');expect(await screen.findByRole('alert')).toHaveTextContent('Persistence-based exposure is restricted');
});
it('surfaces service failure with retry and no numeric result', async () => {
  vi.stubGlobal('fetch',vi.fn(async () => new Response('{"detail":"SYNTHETIC source unavailable"}',{status:503,headers:{'Content-Type':'application/problem+json'}})));
  render(<PopulationPanel dataset={dataset} choice={null} temporary={null} onOverlap={() => {}} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('SYNTHETIC source unavailable');expect(screen.getByRole('button',{name:'Retry population analysis'})).toBeEnabled();
  expect(screen.queryByText('Estimated persons on valid support')).toBeNull();
});

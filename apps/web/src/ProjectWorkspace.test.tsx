import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import ProjectWorkspace from './ProjectWorkspace';
const mocks = vi.hoisted(() => ({ initialize: vi.fn(), login: vi.fn() }));
vi.mock('./identity', () => ({
  initializeIdentity: mocks.initialize, accessToken: async () => 'synthetic-test-token', workspaceRedirect: () => '/?workspace=projects',
  identity: { subject: 'unit-member', hasRealmRole: () => true, tokenParsed: { preferred_username: 'unit member' }, login: mocks.login, clearToken: vi.fn(), logout: vi.fn() },
}));
vi.mock('./WorkspaceMap', () => ({ WorkspaceMap: () => <div aria-label="Map alternative">Map test double</div> }));
const projectId = '30000000-0000-4000-8000-000000000001';
const secondId = '30000000-0000-4000-8000-000000000002';
const aoiId = '40000000-0000-4000-8000-000000000001';
const fixture = { id: aoiId, aoiId, projectId, name: 'Unit boundary', version: 1, archived: false, createdAt: '2026-01-01T00:00:00Z', geometry: { type: 'Polygon', coordinates: [[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.4]]] } };
const fetcher = vi.fn(async (request: Request) => {
  const path = new URL(request.url).pathname;
  const body = path === '/api/v1/study/snapshot' ? { schemaVersion: '1.0.0', projectId, aoiVersionId: aoiId, thermal: [], vegetation: [], hotspots: [], catalogues: [], acquisitions: [], approvedStudy: [], scientificStatus: 'EXPLORATORY', comparabilityStatus: 'DRAFT', independentValidation: 'NOT_PERFORMED', scientificallyAcceptedObservationCount: null, acceptedCountNullReason: 'SCIENTIFIC_ACQUISITION_REVIEW_NOT_APPROVED', release: 'RESEARCH_ONLY' } : path === '/api/v1/projects' ? { items: [{ id: projectId, name: 'Unit project', dataMode: 'REAL', createdAt: fixture.createdAt }, { id: secondId, name: 'Other project', dataMode: 'SYNTHETIC', createdAt: fixture.createdAt }], nextCursor: null }
    : { items: path.includes(secondId) ? [] : [fixture], nextCursor: null };
  return new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } });
});
beforeEach(() => {
  sessionStorage.clear(); mocks.initialize.mockResolvedValue(true); vi.stubGlobal('fetch', fetcher); fetcher.mockClear();
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() }));
});
afterEach(() => vi.unstubAllGlobals());
describe('Authenticated workspace', () => {
  it('filters the loaded library without silently changing authorized project scope', async () => {
    const user = userEvent.setup(); render(<ProjectWorkspace />);
    await screen.findByRole('option', { name: 'Unit boundary · v1' });
    const project = screen.getByLabelText('Project', { exact: true });
    await user.click(screen.getByRole('button', { name: 'Synthetic projects' }));
    const library = screen.getByLabelText('Loaded projects');
    expect(library).not.toHaveTextContent('Unit project');
    expect(library).toHaveTextContent('Other project');
    expect(project).toHaveValue(projectId);
    await user.type(screen.getByRole('searchbox', { name: 'Search loaded projects' }), 'missing');
    expect(screen.getByText('No matching loaded projects')).toBeVisible();
    expect(project).toHaveValue(projectId);
    await user.clear(screen.getByRole('searchbox', { name: 'Search loaded projects' }));
    await user.click(screen.getByRole('button', { name: /Select project.*Other project/ }));
    await waitFor(() => expect(project).toHaveValue(secondId));
    expect(await screen.findByText('No study boundaries')).toBeVisible();
    expect(screen.getByLabelText('Selected AOI')).toHaveValue('');
  });
  it('keeps the existing explicit data mode in the project creation request', async () => {
    const user = userEvent.setup(); render(<ProjectWorkspace />);
    await screen.findByRole('option', { name: 'Unit boundary · v1' });
    await user.click(screen.getByText('Create project', { exact: true, selector: 'summary' }));
    await user.type(screen.getByLabelText('Project name'), 'New unit project');
    await user.selectOptions(screen.getByLabelText('Project data mode'), 'SYNTHETIC');
    let submitted: unknown;
    fetcher.mockImplementationOnce(async (request: Request) => {
      submitted = await request.json();
      return new Response(JSON.stringify({ id: secondId, name: 'New unit project', dataMode: 'SYNTHETIC', createdAt: fixture.createdAt }), { headers: { 'Content-Type': 'application/json' } });
    });
    await user.click(screen.getByRole('button', { name: 'Create project' }));
    await waitFor(() => expect(submitted).toEqual({ name: 'New unit project', dataMode: 'SYNTHETIC' }));
    expect(await screen.findByText('Created New unit project. Choose or create a study boundary to begin.')).toBeVisible();
  });
  it('retains real AOI selection across questions and resets it when switching project scope', async () => {
    const user = userEvent.setup(); render(<ProjectWorkspace />);
    await screen.findByRole('option', { name: 'Unit boundary · v1' });
    const selection = screen.getByLabelText('Selected AOI');
    await user.selectOptions(selection, aoiId);
    for (const question of ['Who is affected?', 'What can we change?', 'What if we intervene?', 'Where should we invest first?', 'Did the intervention work?']) {
      await user.click(screen.getByRole('button', { name: new RegExp(question.replace('?', '\\?')) }));
      expect(selection).toHaveValue(aoiId);
    }
    expect(screen.getByText('REAL PROJECT · RESEARCH ONLY')).toBeVisible();
    expect(screen.queryByText('52.1°C')).not.toBeInTheDocument();
    await user.click(screen.getByText(/Study connection ·/));
    await user.click(screen.getByRole('button', { name: 'Edit selected AOI' }));
    expect(screen.getByLabelText('AOI name')).toHaveValue('Unit boundary');
    await user.selectOptions(screen.getByLabelText('Project', { exact: true }), secondId);
    await waitFor(() => expect(screen.getByLabelText('Selected AOI')).toHaveValue(''));
    expect(screen.getByLabelText('AOI name')).toHaveValue('');
    expect(screen.getByText('SYNTHETIC PROJECT · NOT REAL OBSERVATIONS')).toBeVisible();
  });
  it('rejects malformed geometry before a save request', async () => {
    const user = userEvent.setup(); render(<ProjectWorkspace />);
    await screen.findByLabelText('Selected AOI');
    await user.click(screen.getByText('Create or edit study boundary', { exact: true }));
    await user.type(screen.getByLabelText('AOI name'), 'Malformed boundary');
    await user.clear(screen.getByLabelText('AOI geometry (GeoJSON)'));
    await user.type(screen.getByLabelText('AOI geometry (GeoJSON)'), 'invalid');
    await user.click(screen.getByRole('button', { name: 'Save AOI' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Geometry must be valid GeoJSON');
    expect(fetcher.mock.calls.every(([request]) => request.method === 'GET')).toBe(true);
  });
  it('shows a retryable error when identity initialization fails', async () => {
    mocks.initialize.mockRejectedValueOnce(new Error('network failed')); render(<ProjectWorkspace />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Sign-in is unavailable');
    expect(screen.getByRole('button', { name: 'Retry connection' })).toBeVisible();
    expect(fetcher).not.toHaveBeenCalled();
  });
});

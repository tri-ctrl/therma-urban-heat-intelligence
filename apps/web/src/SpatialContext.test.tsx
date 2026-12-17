import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SpatialContext } from './SpatialContext';
vi.mock('./HeatProfile', () => ({ HeatProfile: () => null }));
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token' }));
afterEach(() => vi.unstubAllGlobals());
it('labels partial exploratory context, preserves buffer selection and exposes complete source evidence', async () => {
  vi.stubGlobal('fetch',vi.fn(async (request:Request) => {
    const url=new URL(request.url); let data:unknown;
    if (url.pathname.endsWith('/layers')) data={items:[{runId:'hotspot'}]};
    else if (url.pathname.endsWith('/catalogues')) data={items:[{runId:'objects'}]};
    else if (url.pathname.endsWith('/hotspots')) data={items:[{component_id:'a'.repeat(64),area_m2:30000}],nextCursor:null};
    else data={objectCount:0,categories:[],coverage:{withinRetainedAOIFraction:.5},limitations:['Outside support unavailable'],product:{limitations:['Weather NOT_ESTABLISHED'],provenance:[{runId:'original',sourceSummary:{historicalAlignment:false}}]}};
    return new Response(JSON.stringify(data),{headers:{'Content-Type':'application/json'}});
  }));
  render(<SpatialContext projectId="SYNTHETIC" aoiVersionId="fixture"/>);
  expect(await screen.findByText(/50.00% of requested context/)).toBeVisible();
  expect(screen.getByText(/Mapped zero is not confirmed absence/)).toBeVisible();
  await userEvent.selectOptions(screen.getByLabelText('Context buffer'),'500');
  expect(screen.getByLabelText('Context buffer')).toHaveValue('500');
  await screen.findByText(/50.00% of requested context/);
  await userEvent.click(screen.getByText('Context evidence and limitations'));
  expect(screen.getByLabelText('Context provenance')).toHaveTextContent('historicalAlignment');
  expect(screen.getByText('Weather NOT_ESTABLISHED')).toBeVisible();
});
it('shows service failures and unavailable inputs with retry',async()=>{
  vi.stubGlobal('fetch',vi.fn(async()=>new Response(JSON.stringify({detail:'Context source unavailable'}),{status:503,headers:{'Content-Type':'application/problem+json'}})));
  render(<SpatialContext projectId="SYNTHETIC" aoiVersionId="fixture"/>);
  expect(await screen.findByRole('alert')).toHaveTextContent('Context source unavailable');
  expect(screen.getByRole('button',{name:'Refresh spatial context'})).toBeEnabled();
});

import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HeatProfile } from './HeatProfile';
vi.mock('./identity',()=>({accessToken:async()=> 'SYNTHETIC-token'}));
vi.mock('./HeatDiagnosis',()=>({HeatDiagnosis:()=>null}));
vi.mock('./ExposureSummary',()=>({ExposureSummary:()=>null}));
vi.mock('./Recommendations',()=>({Recommendations:()=>null}));
afterEach(()=>vi.unstubAllGlobals());
const props={projectId:'SYNTHETIC',aoiVersionId:'fixture',hotspotRunId:'hotspot',catalogueRunId:'objects',componentId:'a'.repeat(64),bufferMeters:100};
it('preserves negative NDVI, unavailable LST, separate dates and exploratory evidence',async()=>{
  vi.stubGlobal('fetch',vi.fn(async(request:Request)=>{
    const url=new URL(request.url);const data=url.pathname.endsWith('/layers')?{items:[{runId:'SYNTHETIC-source'}]}:{componentId:props.componentId,persistence:{cellCount:3,minimumValidDates:5},thermal:{areaWeightedMean:null,nullReason:'NO_VALID_COMPONENT_OBSERVATIONS',sourceAcquiredAt:'2023-09-24T06:46:36Z',validCells:0,matchedCells:3},vegetation:{areaWeightedMean:-.2,sourceAcquiredAt:'2023-09-30T07:02:46Z',validCells:3,matchedCells:3},historicalLandCover:{canopyMissingReason:'SUITABLE_CANOPY_DATA_UNAVAILABLE'},context:{objectCount:0},product:{limitations:['Weather NOT_ESTABLISHED']}};
    return new Response(JSON.stringify(data),{headers:{'Content-Type':'application/json'}});
  }));
  render(<HeatProfile {...props}/>);
  expect(await screen.findByText(/Unavailable: NO_VALID_COMPONENT_OBSERVATIONS/)).toBeVisible();
  expect(screen.getByText(/-0.200/)).toBeVisible();
  expect(screen.getByText(/paired inference disabled/)).toBeVisible();
  await userEvent.click(screen.getByText('Profile evidence and limitations'));
  expect(screen.getByLabelText('Hotspot profile evidence')).toHaveTextContent('2023-09-24');
  expect(screen.getByText('Weather NOT_ESTABLISHED')).toBeVisible();
});
it('shows missing source failure and retry without fabricated profile values',async()=>{
  vi.stubGlobal('fetch',vi.fn(async()=>new Response(JSON.stringify({items:[]}),{headers:{'Content-Type':'application/json'}})));
  render(<HeatProfile {...props}/>);
  expect(await screen.findByRole('alert')).toHaveTextContent('published thermal and vegetation evidence are required');
  expect(screen.getByRole('button',{name:'Refresh hotspot profile'})).toBeEnabled();
});

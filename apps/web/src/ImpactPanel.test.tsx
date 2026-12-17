import { afterEach,expect,it,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ImpactPanel } from './ImpactPanel';
vi.mock('./identity',()=>({accessToken:async()=> 'SYNTHETIC-token'}));
afterEach(()=>vi.unstubAllGlobals());
it('checks explicit null selections and displays insufficient controls without an impact or fabricated interval',async()=>{
  let sent:unknown;
  const fetcher=vi.fn(async(r:Request)=>{sent=await r.json();return new Response(JSON.stringify({status:'NOT_EVALUATED',impactDeltaK:{value:null,unit:'K',nullReason:'INSUFFICIENT_APPROVED_CONTROLS_AND_PERIOD_EVIDENCE'},uncertainty:{lowerK:null,upperK:null,nullReason:'REVIEWED_DATE_BLOCK_SERIES_AND_RESAMPLING_POLICY_UNAVAILABLE'},missingInputs:['APPROVED_MATCHED_CONTROLS_UNAVAILABLE'],requiredSources:['Actual intervention dates'],limitations:[],product:{state:'EXPLORATORY',reviewStatus:'PENDING',independentValidation:'NOT_PERFORMED',provenance:[],limitations:[]}}),{status:200,headers:{'Content-Type':'application/json'}});});vi.stubGlobal('fetch',fetcher);
  const selection={projectId:'SYNTHETIC',aoiVersionId:'fixture',hotspotRunId:'hotspot',catalogueRunId:'objects',componentId:'a'.repeat(64),lstRunId:'thermal',vegetationRunId:'optical',bufferMeters:100};
  render(<ImpactPanel selection={selection} observations={[{runId:'before',date:'2023-09-24T06:46:36Z'}]} controls={[{component_id:selection.componentId},{component_id:'b'.repeat(64)}]} />);
  expect(fetcher).not.toHaveBeenCalled();expect(screen.getByLabelText('Candidate control component')).not.toHaveTextContent(selection.componentId.slice(0,12));
  await userEvent.click(screen.getByRole('button',{name:'Check impact evidence'}));expect(await screen.findByText(/Impact NOT_EVALUATED/)).toHaveTextContent('Impact (K): unavailable');
  expect(sent).toMatchObject({beforeRunId:null,afterRunId:null,controlComponentId:null});
  await userEvent.selectOptions(screen.getByLabelText('Before observation'),'before');expect(screen.queryByText(/Impact NOT_EVALUATED/)).toBeNull();
});

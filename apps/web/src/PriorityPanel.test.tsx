import { afterEach,expect,it,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PriorityPanel } from './PriorityPanel';
vi.mock('./identity',()=>({accessToken:async()=> 'SYNTHETIC-token'}));
afterEach(()=>vi.unstubAllGlobals());
it('requires explicit valid weights, preserves unranked missing data and invalidates stale results',async()=>{
  const fetcher=vi.fn(async()=>new Response(JSON.stringify({candidates:[{id:'SYNTHETIC-version',status:'UNRANKED',score:null,rank:null,missingInputs:['EXPOSURE_UNAVAILABLE','FEASIBILITY_UNAVAILABLE']}],sensitivity:[],metricDefinitions:{},limitations:['SYNTHETIC fixture'],product:{state:'EXPLORATORY',reviewStatus:'PENDING',independentValidation:'NOT_PERFORMED',provenance:[],limitations:[]}}),{status:200,headers:{'Content-Type':'application/json'}}));
  vi.stubGlobal('fetch',fetcher);render(<PriorityPanel projectId="SYNTHETIC" versionId="SYNTHETIC-version" />);
  expect(fetcher).not.toHaveBeenCalled();await userEvent.clear(screen.getByLabelText('Heat weight'));await userEvent.type(screen.getByLabelText('Heat weight'),'0.5');
  await userEvent.click(screen.getByRole('button',{name:'Evaluate priority screening'}));expect(await screen.findByRole('alert')).toHaveTextContent('summing to 1');expect(fetcher).not.toHaveBeenCalled();
  await userEvent.clear(screen.getByLabelText('Heat weight'));await userEvent.type(screen.getByLabelText('Heat weight'),'0.4');
  await userEvent.click(screen.getByRole('button',{name:'Evaluate priority screening'}));expect(await screen.findByText('EXPOSURE_UNAVAILABLE')).toBeVisible();
  expect(screen.getByRole('table')).toHaveTextContent('UNRANKED');expect(screen.getByRole('table')).toHaveTextContent('Unavailable');
  await userEvent.clear(screen.getByLabelText('Heat weight'));expect(screen.queryByRole('table')).toBeNull();
});

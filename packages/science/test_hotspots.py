"""Explicit SYNTHETIC fixtures test A02 maths and scientific sufficiency guards."""
from copy import deepcopy
import pytest
from hotspots import analyze,reference_anomaly,components,GRID
from acquisition import AcquisitionInvalid

def fixture():
    ids=[f'E{200000+100*i}N2700000' for i in range(33)]
    observations=[]
    for i,date in enumerate(['2023-06-01','2023-06-17','2023-07-03','2023-07-19','2023-08-04']):
        observations.append({'cellIds':ids.copy(),'cellAreasM2':[10000.]*len(ids),'geometrySha256':'a'*64,'grid':GRID,'sceneId':f'SYNTHETIC-{i}','sourceSha256':f'{i:064x}',
                             'acquiredAt':date+'T06:45:00Z','sensor':'SYNTHETIC-L9',
                             'valuesC':[-5.]*30+([-1.,-1.,-1.] if i<3 else [-6.,-6.,-6.])})
    return observations,{'kind':'URBAN_RELATIVE','cellIds':ids[:30]}

def test_negative_temperatures_anomalies_and_true_zero_are_valid():
    result=reference_anomaly([-5.]*30+[-9.,0.,-5.],list(range(30)))
    assert result['referenceMedianC']==-5 and result['anomalyK'][-3:]==[-4.,5.,0.]
    assert result['anomalyLabel']=='Urban-relative LST anomaly'

def test_five_unique_dates_persistence_date_bootstrap_and_eight_neighbours():
    observations,reference=fixture();result=analyze(observations,reference,bootstrap_iterations=20)
    assert result['uniqueObservations']==5
    assert all(c['persistence']==.6 and c['validObservations']==5 for c in result['cells'][-3:])
    assert len(result['components'])==1 and len(result['components'][0])==3
    assert result==analyze(observations,reference,bootstrap_iterations=20)
    assert result['config']['bootstrapUnit']=='ACQUISITION_DATE'
    assert components(['E0N0','E100N100','E200N200','E1000N0'],[True]*4)==[['E0N0','E100N100','E200N200']]

def test_repeated_runs_do_not_create_five_observations_or_false_persistence():
    observations,reference=fixture();result=analyze([observations[0]]*5,reference,bootstrap_iterations=20)
    assert result['inputRuns']==5 and result['uniqueObservations']==1
    assert all(c['persistence'] is None and c['nullReason']=='INSUFFICIENT_COMPARABLE_OBSERVATIONS' for c in result['cells'])
    changed=deepcopy(observations[0]);changed['valuesC'][-1]=99
    with pytest.raises(AcquisitionInvalid,match='Conflicting'):analyze([observations[0],changed],reference)

def test_missing_reference_coverage_and_per_cell_denominators():
    missing=reference_anomaly([None]*40,list(range(40)))
    assert missing['referenceMedianC'] is None and all(v is None for v in missing['anomalyK'])
    assert reference_anomaly([-5.]*30+[None]*20,list(range(50)))['referenceMissingReason']=='INSUFFICIENT_REFERENCE_COVERAGE'
    with pytest.raises(AcquisitionInvalid,match='approval'):reference_anomaly([-5.]*30,list(range(30)),'APPROVED_MATCHED')
    observations,reference=fixture();observations[0]['valuesC'][-1]=None
    result=analyze(observations,reference,bootstrap_iterations=20)
    assert result['cells'][-1]['validObservations']==4 and result['cells'][-1]['persistence'] is None
    assert result['cells'][-2]['persistence']==.6

def test_grid_sensor_time_scope_and_nonfinite_inputs_fail_closed():
    observations,reference=fixture()
    for change in [{'grid':{**GRID,'meters':30}},{'sensor':'OTHER'},{'acquiredAt':'2023-07-03T09:45:00Z'},
                   {'acquiredAt':'2023-12-03T06:45:00Z'},{'acquiredAt':'2023-07-03T06:45:00'}]:
        invalid=deepcopy(observations);invalid[2].update(change)
        with pytest.raises(AcquisitionInvalid):analyze(invalid,reference)
    with pytest.raises(AcquisitionInvalid):reference_anomaly([float('nan')]*30,list(range(30)))
    with pytest.raises(AcquisitionInvalid):reference_anomaly([False]*30,list(range(30)))

def test_coverage_uses_clipped_aoi_area_and_duplicate_offsets_are_one_observation():
    observations,reference=fixture()
    # Many tiny boundary fragments must not dilute accepted projected AOI area by cell count.
    for observation in observations:
        for i in range(20):
            observation['cellIds'].append(f'E{210000+i*100}N2700000')
            observation['cellAreasM2'].append(10.)
            observation['valuesC'].append(None)
    result=analyze(observations,reference,bootstrap_iterations=20)
    assert result['scenes'][0]['sceneValidFraction']>.99 and result['cells'][-1]['persistence'] is None
    duplicate=deepcopy(observations[0]);duplicate['acquiredAt']='2023-06-01T10:45:00+04:00'
    assert analyze([observations[0],duplicate],reference,bootstrap_iterations=20)['uniqueObservations']==1

def test_explicit_synthetic_matched_reference_preserves_negative_missing_and_coverage():
    # Numerical fixture only: this token is never a real approval or API authorization.
    values=[45.]*30+[40.,None,0.]
    result=reference_anomaly(values,list(range(30)),'APPROVED_MATCHED','SYNTHETIC_APPROVAL_NOT_REAL')
    assert result['referenceMedianC']==45. and result['referenceValidCells']==30
    assert result['anomalyK'][-3:]==[-5.,None,-45.]
    assert result['anomalyLabel']=='Matched-reference LST anomaly'
    inadequate=reference_anomaly([45.]*29+[None],list(range(30)),'APPROVED_MATCHED','SYNTHETIC_APPROVAL_NOT_REAL')
    assert inadequate['referenceMissingReason']=='INSUFFICIENT_REFERENCE_CELLS'
    assert inadequate['referenceMedianC'] is None and all(v is None for v in inadequate['anomalyK'])

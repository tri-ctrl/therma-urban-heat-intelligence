"""A02 foundation: explicit references, unique observations and missing-safe persistence.

Pure numerical core; durable wrappers control exploratory publication.
Fixtures cannot approve real matched references.
"""
from datetime import datetime,timezone
import hashlib
import json
import math
import re
import numpy as np
from acquisition import AcquisitionInvalid,canonical

VERSION='1.0.0'
GRID={'crs':'EPSG:32640','meters':100,'originEasting':0,'originNorthing':0}

def finite_values(values):
    if any(v is not None and (isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v)) for v in values):
        raise AcquisitionInvalid('Missing observations must be explicit nulls, not nonfinite or boolean values')
    return np.array([np.nan if v is None else v for v in values],dtype='float64')

def reference_anomaly(values,reference_indices,kind='URBAN_RELATIVE',approval=None):
    """Reference fractions count equal-area full 100 m cells, never spatial samples."""
    values=finite_values(values)
    if kind not in ['URBAN_RELATIVE','APPROVED_MATCHED']:raise AcquisitionInvalid('Explicit reference type required')
    if kind=='APPROVED_MATCHED' and not approval:raise AcquisitionInvalid('Matched reference requires separate scientific approval')
    if len(set(reference_indices))!=len(reference_indices) or any(type(i) is not int or not 0<=i<len(values) for i in reference_indices):
        raise AcquisitionInvalid('Unique in-grid reference cell indices required')
    selected=values[reference_indices];valid=int(np.isfinite(selected).sum())
    fraction=valid/len(selected) if len(selected) else 0.
    reason='INSUFFICIENT_REFERENCE_CELLS' if valid<30 else 'INSUFFICIENT_REFERENCE_COVERAGE' if fraction<.7 else None
    baseline=None if reason else float(np.nanmedian(selected))
    return {'referenceMedianC':baseline,'referenceValidCells':valid,'referenceValidFraction':fraction,
            'referenceMissingReason':reason,'referenceKind':kind,
            'anomalyLabel':'Urban-relative LST anomaly' if kind=='URBAN_RELATIVE' else 'Matched-reference LST anomaly',
            'anomalyK':[None if reason or not np.isfinite(v) else float(v-baseline) for v in values]}

def components(cell_ids,hot,minimum=3):
    """Eight-neighbour components on exact stable grid IDs; no diagonal wraparound."""
    positions={}
    for index,identifier in enumerate(cell_ids):
        match=re.fullmatch(r'E(-?\d+)N(-?\d+)',identifier)
        if not match:raise AcquisitionInvalid('Stable projected cell IDs required')
        x,y=map(int,match.groups())
        if x%100 or y%100 or (x,y) in positions:raise AcquisitionInvalid('Unique aligned 100 m cell IDs required')
        positions[x,y]=index
    remaining={position for position,index in positions.items() if hot[index]};groups=[]
    while remaining:
        first=min(remaining);remaining.remove(first);stack=[first];group=[]
        while stack:
            x,y=stack.pop();group.append(cell_ids[positions[x,y]])
            for dx in [-100,0,100]:
                for dy in [-100,0,100]:
                    if (dx or dy) and (x+dx,y+dy) in remaining:
                        remaining.remove((x+dx,y+dy));stack.append((x+dx,y+dy))
        if len(group)>=minimum:groups.append(sorted(group))
    return sorted(groups)

def analyze(observations,reference,threshold_k=3.,persistence_threshold=.6,bootstrap_iterations=200,heartbeat=lambda:None):
    if not 0<len(observations)<=100:raise AcquisitionInvalid('One to 100 bounded observations required')
    if isinstance(threshold_k,bool) or not isinstance(threshold_k,(int,float)) or not math.isfinite(threshold_k) or not 0<=threshold_k<=50:
        raise AcquisitionInvalid('Bounded finite anomaly threshold required')
    if isinstance(persistence_threshold,bool) or not isinstance(persistence_threshold,(int,float)) or not 0<=persistence_threshold<=1:
        raise AcquisitionInvalid('Bounded persistence threshold required')
    if type(bootstrap_iterations) is not int or not 20<=bootstrap_iterations<=1000:raise AcquisitionInvalid('Bounded date-block bootstrap count required')
    ids=observations[0]['cellIds']
    if not 0<len(ids)<=2500:raise AcquisitionInvalid('Bounded approved grid required')
    components(ids,[False]*len(ids))
    areas=finite_values(observations[0]['cellAreasM2'])
    if len(areas)!=len(ids) or not np.isfinite(areas).all() or np.any(areas<=0) or np.any(areas>10000.0001):
        raise AcquisitionInvalid('Explicit positive clipped AOI cell areas required')
    geometry_sha=observations[0]['geometrySha256']
    if not re.fullmatch('[0-9a-f]{64}',geometry_sha):raise AcquisitionInvalid('Exact approved geometry hash required')
    if not isinstance(reference,dict) or set(reference)-{'kind','cellIds','approvalId'} or reference.get('kind') not in ['URBAN_RELATIVE','APPROVED_MATCHED']:
        raise AcquisitionInvalid('Explicit reference definition required')
    reference_ids=reference.get('cellIds',[])
    if not isinstance(reference_ids,list) or len(set(reference_ids))!=len(reference_ids) or any(i not in ids for i in reference_ids):
        raise AcquisitionInvalid('Reference cells must belong to the same grid')
    indices=[ids.index(i) for i in reference_ids]
    if any(areas[i]<10000-1e-4 for i in indices):raise AcquisitionInvalid('Mixed AOI boundary cells cannot enter the reference')
    seen={};unique=[];sensor=None;hours=[]
    for observation in observations:
        heartbeat()
        if observation.get('grid')!=GRID or observation['cellIds']!=ids or len(observation['valuesC'])!=len(ids) or observation.get('cellAreasM2')!=observations[0]['cellAreasM2'] or observation.get('geometrySha256')!=geometry_sha:
            raise AcquisitionInvalid('Every observation must use the same exact ordered approved grid')
        stamp=datetime.fromisoformat(observation['acquiredAt'].replace('Z','+00:00'))
        if stamp.tzinfo is None:raise AcquisitionInvalid('Observation timestamp requires an explicit timezone')
        stamp=stamp.astimezone(timezone.utc)
        if stamp.month not in [6,7,8,9] or not 2023<=stamp.year<=2026:
            raise AcquisitionInvalid('Observation outside the approved summer study')
        if not observation.get('sceneId') or not re.fullmatch('[0-9a-f]{64}',observation.get('sourceSha256','')) or not observation.get('sensor'):
            raise AcquisitionInvalid('Original observation identity, checksum and sensor required')
        # One acquisition remains one observation even when rerun or assigned another run ID.
        key=(observation['sceneId'],stamp.isoformat(),observation['sensor'])
        signature=hashlib.sha256(canonical({'sourceSha256':observation['sourceSha256'],'valuesC':observation['valuesC']}).encode()).hexdigest()
        if key in seen:
            if seen[key]!=signature:raise AcquisitionInvalid('Conflicting versions of one observation require review')
            continue
        seen[key]=signature
        if sensor is None:sensor=observation['sensor']
        if sensor!=observation['sensor']:raise AcquisitionInvalid('Mixed-sensor persistence groups require explicit comparability review')
        hours.append(stamp.hour+stamp.minute/60+stamp.second/3600)
        values=finite_values(observation['valuesC']);coverage=float(areas[np.isfinite(values)].sum()/areas.sum())
        if coverage<.7:
            unique.append({'sceneId':observation['sceneId'],'date':stamp.date().isoformat(),'anomalyK':[None]*len(ids),'referenceMissingReason':'INSUFFICIENT_SCENE_COVERAGE','sceneValidFraction':coverage})
        else:
            unique.append({'sceneId':observation['sceneId'],'date':stamp.date().isoformat(),'sceneValidFraction':coverage,
                           **reference_anomaly(observation['valuesC'],indices,reference['kind'],reference.get('approvalId'))})
    if max(hours)-min(hours)>1:raise AcquisitionInvalid('Acquisition-hour mismatch requires comparability review')
    matrix=np.array([[np.nan if v is None else v for v in scene['anomalyK']] for scene in unique],dtype='float64')
    valid=np.isfinite(matrix);counts=valid.sum(axis=0);dates=sorted({o['date'] for o in unique})
    # Blocks are dates; no spatial pixel or duplicate-run resampling.
    rng=np.random.default_rng(42);blocks=[np.array([i for i,s in enumerate(unique) if s['date']==date]) for date in dates]
    records=[];hot=[]
    for index,identifier in enumerate(ids):
        heartbeat()
        values=matrix[valid[:,index],index];n=int(counts[index]);valid_dates=len({s['date'] for i,s in enumerate(unique) if valid[i,index]})
        reason='INSUFFICIENT_COMPARABLE_OBSERVATIONS' if n<5 or valid_dates<5 else None
        persistence=None if reason else float((values>=threshold_k).sum()/n)
        interval=None
        if reason is None:
            estimates=[]
            for _ in range(bootstrap_iterations):
                selected=np.concatenate([blocks[b] for b in rng.integers(0,len(blocks),size=len(blocks))])
                sample=matrix[selected,index];sample=sample[np.isfinite(sample)]
                if sample.size:estimates.append(float((sample>=threshold_k).sum()/len(sample)))
            interval=[float(v) for v in np.quantile(estimates,[.025,.975])] if estimates else None
        records.append({'cellId':identifier,'validObservations':n,'validDates':valid_dates,
                        'medianAnomalyK':float(np.median(values)) if n else None,
                        'anomalyIqrK':float(np.quantile(values,.75)-np.quantile(values,.25)) if n else None,
                        'persistence':persistence,'nullReason':reason,'persistenceInterval95':interval})
        hot.append(persistence is not None and persistence>=persistence_threshold)
    return {'algorithm':{'id':'HOTSPOT_PERSISTENCE','version':VERSION},'publicationStatus':'UNPUBLISHED_FOUNDATION',
            'inputRuns':len(observations),'uniqueObservations':len(unique),'reference':reference,'scenes':unique,'cells':records,
            'components':components(ids,hot),'config':{'thresholdK':threshold_k,'minimumScenes':5,'persistenceThreshold':persistence_threshold,
            'minimumReferenceCells':30,'minimumReferenceCoverage':.7,'minimumSceneCoverage':.7,'connectivity':8,'minimumComponentCells':3,
            'bootstrapIterations':bootstrap_iterations,'bootstrapSeed':42,'bootstrapUnit':'ACQUISITION_DATE'},
            'reviewStatus':'PENDING','independentValidation':'NOT_PERFORMED',
            'limitations':['Urban-relative anomaly is not nonurban SUHI, air temperature or UTCI.',
                           'Sensor/season/hour checks alone do not establish weather, coastal-distance, elevation or land-cover matching.',
                           'No real matched-reference approval or production/persistence publication is enabled by this foundation.']}

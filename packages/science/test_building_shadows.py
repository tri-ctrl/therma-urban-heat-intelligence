"""Explicit synthetic analytic fixtures; no real-world shadow accuracy claim."""
import math
import pytest
from shapely.geometry import box, Polygon, MultiPolygon, mapping, shape
from shapely.ops import transform, unary_union
from building_shadows import local_instant, solar_position, swept, direction, FORWARD, INVERSE, AREA, calculate, eligible, Unsupported


def test_published_independent_nrel_two_day_cases():
    # Published pvlib0.13.1 test_solarposition.py expected_solpos_multi NREL cases.
    for day,elevation,azimuth in [(17,39.872046,194.340241),(18,39.505196,194.311132)]:
        p=solar_position(f'2003-10-{day}T19:30:30Z',39.742476,-105.1786,1830.14,67)
        assert p['elevationDegrees']==pytest.approx(elevation,abs=0.0001)
        assert p['azimuthDegrees']==pytest.approx(azimuth,abs=0.0001)


def test_timezone_dubai_utc_and_dst_ambiguity():
    assert local_instant('2026-06-21','12:00','Asia/Dubai')=='2026-06-21T08:00:00Z'
    assert local_instant('2026-06-21','12:00','Asia/Dubai')==local_instant('2026-06-21','08:00','UTC')
    for date,time,zone in [('2026-03-08','02:30','America/New_York'),('2026-11-01','01:30','America/New_York'),('2026-01-01','12:01','Asia/Dubai'),('2026-01-01','12:00','Invalid/Zone')]:
        with pytest.raises(ValueError):local_instant(date,time,zone)


@pytest.mark.parametrize('elevation,length',[(45,10),(30,10*math.sqrt(3)),(90,0)])
def test_analytical_length_direction_and_near_zenith(elevation,length):
    actual=10/math.tan(math.radians(elevation))
    assert actual==pytest.approx(length,abs=1e-10)
    g=box(0,0,4,4);shadow=swept(g,-actual,0).difference(g)
    assert shadow.area==pytest.approx(4*length,abs=1e-9)
    dx,dy=direction(54.4,24.5,90,10)
    assert dx<0 and abs(dy)<.3
    dx,dy=direction(54.4,24.5,0,10)
    assert dy<0 and abs(dx)<.3


def test_metric_transform_and_projection_convergence():
    x,y=FORWARD(57,0);assert x==pytest.approx(500000,abs=1e-6);assert y==0
    lon,lat=INVERSE(*FORWARD(54.4,24.5));assert lon==pytest.approx(54.4);assert lat==pytest.approx(24.5)
    dx,dy=direction(54.4,24.5,0,100)
    assert abs(dx)>1  # True south differs from grid south off the central meridian.
    assert math.hypot(dx,dy)==pytest.approx(100,abs=.1)


def test_concave_multipart_holes_and_supported_elevated_prism():
    concave=Polygon([(0,0),(4,0),(4,1),(1,1),(1,4),(0,4)])
    result=swept(concave,1,0);assert result.is_valid;assert not result.covers(box(2,2,3,3))
    hole=Polygon(box(0,0,10,10).exterior.coords,[box(2,2,8,8).exterior.coords])
    result=swept(hole,1,0);assert result.is_valid;assert result.intersection(box(3,3,7,7)).area==0
    parts=MultiPolygon([box(0,0,1,1),box(10,0,11,1)])
    assert swept(parts,2,0).area==pytest.approx(6)
    assert swept(box(0,0,1,1),10,0,.5).bounds==pytest.approx((5,0,11,1))


def fixture():
    x,y=FORWARD(54.4,24.5)
    def wgs(g):return mapping(transform(INVERSE,g))
    objs=[dict(id=str(i),sourceId=f'SYNTHETIC:{i}',geometry=wgs(box(x+i*5,y,x+i*5+10,y+10)),heightM=10,baseM=0,heightClass='EXPLICIT_SOURCE_HEIGHT') for i in range(2)]
    return dict(aoi=wgs(box(x-100,y-100,x+100,y+100)),requested=wgs(box(x-100,y-100,x+100,y+100)),date='2026-12-16',localTime='09:00',timezone='Asia/Dubai',catalogueRunId='SYNTHETIC-catalogue',objects=objs)


def test_union_building_exclusion_and_requested_clipping():
    q=fixture();r=calculate(q)
    assert r['status']=='PARTIAL' and r['eligibleObjectCount']==2
    buildings=unary_union([transform(FORWARD,shape(o['geometry'])) for o in q['objects']])
    actual=transform(FORWARD,shape(r['shadowLayer']['features'][0]['geometry']))
    assert actual.intersection(buildings).area<1e-5
    assert actual.is_valid and r['modelledUnionedShadowAreaM2']==r['modelledShadowIntersectionAreaM2']
    # Independent analytic convex-prism hull for these box fixtures, then union.
    from shapely.affinity import translate
    sun=r['solar'];projections=[]
    for o in q['objects']:
        g=transform(FORWARD,shape(o['geometry']));p=shape(o['geometry']).representative_point()
        dx,dy=direction(p.x,p.y,sun['azimuthDegrees'],10/math.tan(math.radians(sun['elevationDegrees'])))
        projections.append(unary_union([g,translate(g,xoff=dx,yoff=dy)]).convex_hull)
    expected=unary_union(projections).difference(buildings)
    assert actual.symmetric_difference(expected).area<1e-5
    assert actual.area<sum(g.difference(buildings).area for g in projections)
    q['requested']=mapping(transform(INVERSE,actual.envelope.buffer(-2)));clipped=calculate(q)
    assert clipped['modelledShadowIntersectionAreaM2']<r['modelledShadowIntersectionAreaM2']


def test_night_low_sun_unknown_and_unsupported(monkeypatch):
    import building_shadows as module
    q=fixture();q['objects'][0]['heightM']=None;q['objects'][1]['baseM']=None
    r=calculate(q);assert r['unknownHeightCount']==1 and r['eligibleObjectCount']==0
    assert r['modelledShadowAreaFraction'] is None and r['status']=='UNSUPPORTED'
    for elevation,reason in [(-1,'SUN_BELOW_HORIZON'),(4.99,'LOW_SUN_BELOW_5_DEGREES'),(5,'REQUIRED_SHADOW_LENGTH_EXCEEDS_10000M_NO_TRUNCATION'),(90,None)]:
        monkeypatch.setattr(module,'solar_position',lambda *args:{'elevationDegrees':elevation,'azimuthDegrees':90})
        q=fixture();q['objects'][0]['heightM']=1000
        r=calculate(q);assert r['nullReason']==reason
        if elevation==90:assert r['modelledShadowIntersectionAreaM2']==pytest.approx(0,abs=1e-6)
    q=fixture();q['requested']={'type':'LineString','coordinates':[[54.4,24.5],[54.41,24.5]]}
    with pytest.raises(Unsupported):calculate(q)
    q=fixture();q['objects'][0]['geometry']={'type':'Point','coordinates':[54.4,24.5]}
    r=calculate(q);assert r['excludedObjectCount']==1
    assert eligible({'heightM':10,'baseM':None},box(0,0,1,1))=='SUPPORTED_EXPLICIT_BASE_REQUIRED'


def test_retained_caster_outside_receiver_casts_before_aoi_clipping(monkeypatch):
    import building_shadows as module
    monkeypatch.setattr(module,'solar_position',lambda *args:{'elevationDegrees':45,'azimuthDegrees':90})
    q=fixture();x,y=FORWARD(54.4,24.5)
    wgs=lambda g:mapping(transform(INVERSE,g))
    q['aoi']=q['requested']=wgs(box(x,y,x+10,y+10))
    q['objects']=[{**q['objects'][0],'geometry':wgs(box(x+11,y+2,x+13,y+8))}]
    r=calculate(q);assert r['modelledShadowIntersectionAreaM2']>40
    assert r['buildingFootprintAreaM2']==pytest.approx(0,abs=1e-7)
    assert r['modelledUnionedShadowAreaM2']==r['modelledShadowIntersectionAreaM2']

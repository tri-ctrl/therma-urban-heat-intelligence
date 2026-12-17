"""Private geometric solar calculation; no client heights or claims accepted."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from catalog_routes import service_identity
from solar import solar_position

router = APIRouter(prefix='/internal/solar', dependencies=[Depends(service_identity)])


class PositionRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    timeUtc: str = Field(max_length=64)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@router.post('/position')
def position(request: PositionRequest):
    try:
        return solar_position(request.timeUtc, request.latitude, request.longitude)
    except (ValueError, OverflowError):
        raise HTTPException(422, 'Valid location and offset-qualified time within1900–2100 required')

# No public arbitrary geometry/height execution: Spring supplies retained scoped data.
from fastapi import Request
from pydantic import ValidationError
from building_shadows import calculate, Unsupported
from shapely.errors import GEOSException
from pedestrian_shading import analyse, MAX_PATHS
from intervention_shadows import analyse_intervention
import threading

_shadow_slot = threading.BoundedSemaphore(1)


class ShadowRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    date: str = Field(max_length=10)
    localTime: str = Field(max_length=5)
    timezone: str = Field(max_length=64)
    aoi: dict
    requested: dict
    catalogueRunId: str = Field(max_length=36)
    objects: list[dict] = Field(max_length=2000)
    paths: list[dict] | None = Field(default=None, max_length=MAX_PATHS)
    comparePedestrian: bool = False
    intervention: dict | None = None


def calculate_request(request):
    paths = request['paths']
    def simulate(inputs, include_layers):
        receiver = None
        if paths is not None:
            def receiver(requested, supported, footprint_mask, shadow, reason, **extra):
                return analyse(paths, requested, supported, footprint_mask, shadow, reason, include_layers, **extra)
        proposed = inputs.get('intervention')
        def intervention(*args):
            return analyse_intervention(proposed, *args)
        return calculate(inputs, receiver, intervention if proposed is not None else None)

    result = simulate(request, True)
    if paths is not None and request['comparePedestrian']:
        samples = []
        for label, time in [('Morning', '09:00'), ('Midday', '12:00'), ('Afternoon', '15:00')]:
            try:
                sample = result if time == request['localTime'] else simulate({**request, 'localTime': time}, False)
                metrics = {k: v for k, v in sample['pedestrian'].items() if not k.endswith('Layer')}
                samples.append({'label': label, 'localTime': time, 'timeUtc': sample['simulation']['timeUtc'], **metrics})
            except (Unsupported, GEOSException, ValueError) as ex:
                reason = str(ex) if isinstance(ex, Unsupported) else 'COMPARISON_INSTANT_UNSUPPORTED'
                samples.append({'label': label, 'localTime': time, 'status': 'UNSUPPORTED', 'nullReason': reason,
                                'modelledShadedLengthM': None, 'modelledShadedFraction': None})
        result['pedestrian']['comparison'] = samples
    return result


@router.post('/shadows')
async def shadows(request: Request):
    # Read a bounded stream before JSON decoding, including chunked requests.
    body=bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body)>8_388_608:
            raise HTTPException(413,'Shadow request exceeds8MiB')
    try:
        parsed=ShadowRequest.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422,'Bounded retained shadow inputs required')
    if not _shadow_slot.acquire(blocking=False):
        raise HTTPException(429,'Shadow computation capacity busy; retry')
    try:
        # Offload CPU work so readiness/cancellation connections remain responsive.
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(calculate_request, parsed.model_dump())
    except (Unsupported, GEOSException) as ex:
        return {'status':'UNSUPPORTED','nullReason':str(ex) if isinstance(ex,Unsupported) else 'GEOMETRIC_OPERATION_UNSUPPORTED','classification':'MODELLED','support':'PARTIAL'}
    except (ValueError, TypeError, KeyError, OverflowError):
        raise HTTPException(422,'Valid explicit local time and retained geometry required')
    finally:
        _shadow_slot.release()

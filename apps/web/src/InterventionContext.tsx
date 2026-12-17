import { useEffect, useMemo, useState } from 'react';
import { createThermaClient } from './api/client';
import type { components } from './api/generated';
import { accessToken } from './identity';
import { StatusNotice } from './StatusNotice';
import { shadowTime } from './ShadowSimulation';
import type { Readable } from 'openapi-typescript-helpers';

type Screening = Readable<components['schemas']['InterventionScreening']>;
type Scope = { projectId: string; aoiVersionId: string; catalogueRunId: string | null; thermalRunId: string | null; opticalRunId: string | null };
type ContextResult<T> = { key: string; data?: T; error?: string; pending?: boolean };
type ApiResult<T> = { data?: T; error?: { detail?: string } };
const format = (value: number | null | undefined, digits = 1) => value == null ? 'Unavailable' : value.toFixed(digits);
const percent = (value: number | null | undefined) => value == null ? 'Unavailable' : `${(value * 100).toFixed(1)}%`;

function useContextResult<T>(key: string, request: (signal: AbortSignal) => Promise<ApiResult<T>>): ContextResult<T> {
  const [state, setState] = useState<ContextResult<T>>({ key: '' });
  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    void request(controller.signal).then(response => {
      if (!response.data) throw new Error(response.error?.detail ?? 'Source service unavailable.');
      if (!controller.signal.aborted) setState({ key, data: response.data });
    }).catch(error => {
      if (!controller.signal.aborted) setState({ key, error: error instanceof Error ? error.message : 'Source service unavailable.' });
    });
    return () => controller.abort();
  }, [key]);
  return state.key === key ? state : { key, pending: !!key };
}

export function InterventionContext({ screening, scope, populationRunId }: { screening: Screening; scope: Scope; populationRunId: string }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [revision, setRevision] = useState(0);
  const [date, setDate] = useState(() => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Dubai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()));
  const [minutes, setMinutes] = useState(720);
  const [time, setTime] = useState<{ date: string; localTime: string } | null>(null);
  const geometry = screening.proposalGeometry as components['schemas']['Geometry'];
  const { projectId, aoiVersionId, catalogueRunId, thermalRunId, opticalRunId } = scope;
  const common = { projectId, aoiVersionId, geometry, bufferMeters: 0 as const, purpose: 'RESEARCH' as const };
  const base = JSON.stringify([common, revision]);
  const vegetation = useContextResult(catalogueRunId ? JSON.stringify([base,catalogueRunId,thermalRunId,opticalRunId]) : '', signal =>
    api.POST('/gis/vegetation', { signal, body: { ...common, catalogueRunId: catalogueRunId!, thermalRunId, opticalRunId } }));
  const morphology = useContextResult(catalogueRunId ? JSON.stringify([base,catalogueRunId]) : '', signal =>
    api.POST('/gis/morphology', { signal, body: { ...common, catalogueRunId: catalogueRunId! } }));
  const population = useContextResult(populationRunId ? JSON.stringify([base,populationRunId]) : '', signal =>
    api.POST('/population/summaries', { signal, body: { ...common, populationRunId } }));
  const shadows = useContextResult(time && catalogueRunId ? JSON.stringify([base,time,catalogueRunId]) : '', signal =>
    api.POST('/gis/shadows', { signal, body: { ...common, catalogueRunId: catalogueRunId!, ...time!, timezone: 'Asia/Dubai', pedestrianMode: true } }));
  const vegetationData = vegetation.data;
  const morphologyData = morphology.data;
  const populationData = population.data;
  const shadowData = shadows.data;
  const stats = morphologyData?.statistics;
  const nearby = screening.nearbyContext;
  const errors = [['Vegetation and observed imagery',vegetation.error],['Building morphology',morphology.error],['Estimated population',population.error],['Pedestrian shading',shadows.error]]
    .filter((pair): pair is [string,string] => !!pair[1]);

  return <section className="gis-feature" aria-label="Candidate planning context">
    <h4>Candidate planning context</h4>
    <p>Footprint indicators use authorized AOI support. Nearby mapped context uses a 100 m buffer around the footprint. Source dates are independent.</p>
    {nearby ? <dl>
      <dt>Nearby mapped pedestrian infrastructure</dt><dd>{nearby.pedestrianSegments} segment records · {format(nearby.pedestrianLengthM)} m unioned length</dd>
      <dt>Nearby mapped facilities</dt><dd>{nearby.schools} schools · {nearby.hospitals} hospitals · {nearby.parks} parks · {nearby.transportStops} transport stops</dd>
      <dt>Nearby geographic support</dt><dd>{percent(nearby.aoiCoverageFraction)} of 100 m context within the study</dd>
    </dl> : <p>Mapped surroundings unavailable · {screening.nearbyContextNullReason?.replaceAll('_',' ').toLowerCase()}.</p>}
    {[vegetation,morphology,population,shadows].some(result => result.pending)
      && <StatusNotice kind="loading" title="Loading planning indicators">Reading the selected local research sources.</StatusNotice>}
    {!catalogueRunId && <p>Mapped vegetation, morphology and pedestrian shading require a retained urban catalogue. Choose one in Layers and screen again.</p>}
    {errors.length > 0 && <><ul>{errors.map(([label,error]) => <li key={label}>{label} unavailable · {error}</li>)}</ul><button onClick={() => setRevision(value => value + 1)}>Retry planning context</button></>}
    {vegetationData && <dl>
      {(['lst','ndvi'] as const).map(kind => {
        const indicator = vegetationData[kind];
        const source = vegetationData.sources[kind]?.summary as Record<string,unknown> | undefined;
        return <div key={kind}><dt>{kind === 'lst' ? 'Observed LST · surface temperature' : 'Observed NDVI · unitless'}</dt>
          <dd>{indicator.mean == null ? `Unavailable · ${indicator.nullReason}` : `${format(indicator.mean,kind === 'lst' ? 2 : 3)}${kind === 'lst' ? ' °C' : ''} · ${percent(indicator.validCoverageFraction)} valid area`}
          {source?.sourceAcquiredAt ? <small> · {String(source.sourceAcquiredAt)}</small> : null}</dd></div>;
      })}
      <dt>Mapped vegetation coverage</dt><dd>{percent(vegetationData.mapped.mappedVegetationRatio)} of AOI-supported area · inventory incomplete</dd>
      <dt>Historical vegetation · WorldCover 2021</dt><dd>{percent(vegetationData.historicalLandCover.vegetationFractionOfClassifiedSupport)} of classified support · {percent(vegetationData.historicalLandCover.validCoverageFraction)} valid coverage</dd>
    </dl>}
    {stats && <dl><dt>Mapped building morphology</dt><dd>{stats.mappedBuildingCount} footprint records · {percent(stats.builtUpRatio)} mapped area · {stats.knownHeightCount} heights reported / {stats.unknownHeightCount} unknown</dd></dl>}
    {!populationRunId && <p>Estimated residential population unavailable · choose a retained population publication in Layers.</p>}
    {populationData && <dl><dt>Estimated residential population · WorldPop 2020</dt>
      <dd>{format(populationData.estimatedPopulationOnValidSupport,2)} estimated persons on valid native support · {percent(populationData.validCoverageFraction)} valid area.</dd>
      <dt>Whole footprint estimate</dt><dd>{populationData.residentialPopulationProxy == null ? `Unavailable · ${populationData.nullReason}` : format(populationData.residentialPopulationProxy,2)} · modelled residential context.</dd>
    </dl>}
    {catalogueRunId && <fieldset>
      <legend>Existing pedestrian shading · selected time</legend>
      <label>Baseline date<input type="date" value={date} onChange={e => { setDate(e.target.value); setTime(null); }} /></label>
      <label>Baseline local time · {shadowTime(minutes)}<input type="range" min="0" max="1425" step="15" value={minutes} onChange={e => { setMinutes(Number(e.target.value)); setTime(null); }} /></label>
      <button disabled={!date} onClick={() => setTime({ date, localTime: shadowTime(minutes) })}>Load modelled baseline shade</button>
      <p>Asia/Dubai · retained buildings · partial ground support.</p>
      {shadowData && <dl><dt>MODELLED shaded pedestrian length within the footprint</dt><dd>{format(shadowData.pedestrian?.modelledShadedLengthM)}{shadowData.pedestrian?.modelledShadedLengthM == null ? ` · ${shadowData.pedestrian?.nullReason ?? shadowData.nullReason ?? 'Known shade support unavailable'}` : ' m'}</dd>
      <dt>Supported length / unresolved mapped length</dt><dd>{format(shadowData.pedestrian?.supportedLengthM)} m / {format(shadowData.pedestrian?.unresolvedLengthM)} m · sunlight conditions unknown on unresolved lengths</dd></dl>}
    </fieldset>}
    <p>LST describes surface temperature. NDVI describes spectral greenness. Population describes estimated residential distribution. Occupancy, canopy, air temperature, UTCI and cooling remain unknown.</p>
    <details><summary>Planning context sources, QA and coverage</summary><pre tabIndex={0}>{JSON.stringify({
      mappedInventory: screening.source,
      vegetation: vegetationData ? { sources: vegetationData.sources, limitations: vegetationData.limitations } : null,
      morphology: morphologyData ? { sources: morphologyData.sources, limitations: morphologyData.limitations } : null,
      population: populationData ? { source: populationData.populationRunId, manifestSha256: populationData.populationManifestSha256, product: populationData.sourceProduct, limitations: populationData.limitations } : null,
      pedestrianShading: shadowData ? { source: shadowData.source, simulation: shadowData.simulation, limitations: shadowData.limitations } : null,
    }, null, 2)}</pre></details>
  </section>;
}

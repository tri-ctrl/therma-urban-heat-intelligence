import { areas, type Area, type WorkspaceState } from './data';

const locations = [[125, 100], [290, 120], [375, 255]];
export function SchematicMap({ area, layer, onSelect }: {
  area: Area; layer: WorkspaceState['layer']; onSelect: (id: Area['id']) => void;
}) {
  const colors = layer === 'Heat' ? ['#e8a24e', '#d84d3f', '#659f7b']
    : layer === 'Vegetation' ? ['#91b779', '#d9dcb2', '#367e55']
    : layer === 'Shade' ? ['#a2bac5', '#d8e0df', '#5485a1'] : ['#b9c8b9', '#b9c8b9', '#8eb486'];
  return <>
    <div className="map-canvas">
      <svg viewBox="0 0 560 350" preserveAspectRatio="none" role="img" aria-label="Synthetic urban schematic. Use the area buttons or selected area list to select a place.">
        <defs><clipPath id="synthetic-land"><path d="M0 0H450L435 75 475 130 465 210 505 270 490 350H0Z" /></clipPath>
          {colors.map((color, index) => <radialGradient id={`synthetic-gradient-${index}`} key={color + index}>
            <stop stopColor={color} stopOpacity=".95" /><stop offset=".5" stopColor={color} stopOpacity=".65" /><stop offset="1" stopColor={color} stopOpacity="0" />
          </radialGradient>)}
        </defs>
        <rect width="560" height="350" fill="#c0dce1" />
        <g clipPath="url(#synthetic-land)"><rect width="560" height="350" fill="#e5e8dc" />
          {Array.from({ length: 9 }, (_, i) => <path key={i} d={`M${i * 65 - 40} 0L${i * 65 + 20} 350 M0 ${i * 43}L560 ${i * 43 - 30}`} stroke="#fffdf6" strokeWidth="10" />)}
          {Array.from({ length: 100 }, (_, i) => <rect key={i} x={10 + i * 73 % 520} y={10 + i * 47 % 330} width={10 + i % 18} height={8 + i % 14} rx="1" fill="#b8beb5" />)}
          <path d="M325 190L438 205 463 295 343 312 305 255Z" fill="#9fc396" />
          {locations.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={i === 1 ? 145 : 100} fill={`url(#synthetic-gradient-${i})`} />)}
        </g>
      </svg>
      {areas.map((item, index) => <button key={item.id} className="map-choice"
        style={{ left: `${locations[index][0] / 560 * 100}%`, top: `${locations[index][1] / 350 * 100}%` }}
        aria-label={`Select ${item.name}`} aria-pressed={item.id === area.id} onClick={() => onSelect(item.id)}>
        {layer === 'Heat' ? `${item.lst}°C` : layer === 'Vegetation' ? `${item.vegetation}%` : layer === 'Shade' ? `${item.shade}%` : index + 1}
      </button>)}
    </div>
    {layer !== 'Objects' ? <div className="legend" aria-label={`${layer} legend, synthetic values`}>
      <div className={`legend-scale scale-${layer.toLowerCase()}`} />
      <div className="row"><span>{layer === 'Heat' ? '30°C' : '0%'}</span><span>{layer === 'Heat' ? 'Land surface temperature' : `${layer} coverage`}</span><span>{layer === 'Heat' ? '55°C' : '100%'}</span></div>
    </div> : <p className="muted">Urban objects · synthetic geometry</p>}
  </>;
}

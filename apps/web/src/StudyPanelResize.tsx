import { useRef } from 'react';

export function StudyPanelResize({ side, width, min, max, change }: {
  side: 'layers' | 'inspector'; width: number; min: number; max: number; change: (width: number) => void;
}) {
  const drag = useRef<{ x: number; width: number } | null>(null);
  const direction = side === 'layers' ? 1 : -1;
  const resize = (value: number) => change(Math.max(min, Math.min(max, value)));
  return <div className={`study-panel-resize resize-${side}`} role="separator" tabIndex={0}
    aria-label={`Resize ${side === 'layers' ? 'layer' : 'inspector'} panel`} aria-orientation="vertical"
    aria-controls={`study-${side}`} aria-valuemin={min} aria-valuemax={max} aria-valuenow={width}
    onKeyDown={event => {
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault(); resize(width + (event.key === 'ArrowRight' ? 16 : -16) * direction);
      } else if (event.key === 'Home' || event.key === 'End') {
        event.preventDefault(); resize(event.key === 'Home' ? min : max);
      }
    }}
    onPointerDown={event => {
      if (event.button !== 0) return;
      drag.current = { x: event.clientX, width }; event.currentTarget.setPointerCapture(event.pointerId);
    }}
    onPointerMove={event => { if (drag.current) resize(drag.current.width + (event.clientX - drag.current.x) * direction); }}
    onPointerUp={event => { drag.current = null; event.currentTarget.releasePointerCapture(event.pointerId); }}
    onPointerCancel={() => { drag.current = null; }} onLostPointerCapture={() => { drag.current = null; }} />;
}

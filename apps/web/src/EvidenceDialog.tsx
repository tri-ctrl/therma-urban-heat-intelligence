import { useEffect, useRef, type KeyboardEvent } from 'react';

export function EvidenceDialog({ finding, onClose }: { finding: string | null; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (finding && !dialog.current?.open) dialog.current?.showModal();
    if (!finding && dialog.current?.open) dialog.current.close();
  }, [finding]);
  function containFocus(event: KeyboardEvent<HTMLDialogElement>) {
    if (event.key !== 'Tab') return;
    const controls = Array.from(event.currentTarget.querySelectorAll<HTMLElement>(
      'button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), [tabindex="0"]',
    ));
    const first = controls[0], last = controls.at(-1);
    if (first && last && ((!event.shiftKey && document.activeElement === last)
      || (event.shiftKey && document.activeElement === first))) {
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
    }
  }
  return <dialog ref={dialog} className="evidence-dialog" aria-labelledby="evidence-title" onClose={onClose} onKeyDown={containFocus}>
    <div className="row"><span className="demo-label">SYNTHETIC EVIDENCE</span><form method="dialog"><button autoFocus>Close evidence</button></form></div>
    <h2 id="evidence-title">Evidence and limitations</h2><p>{finding}</p>
    <dl className="evidence-list">
      <dt>Source</dt><dd>Approved synthetic design fixture · version 1</dd>
      <dt>Finding type</dt><dd>SYNTHETIC</dd>
      <dt>Acquisition timestamp</dt><dd>Unavailable · no satellite observation</dd>
      <dt>Native resolution / QA</dt><dd>Not applicable to synthetic fixtures</dd>
      <dt>Proposed analysis grid</dt><dd>100 m · not a processed output</dd>
      <dt>Confidence</dt><dd>Not assessed</dd>
      <dt>Review status</dt><dd>Pending · not scientifically validated</dd>
    </dl>
    <p className="note">Values and geometry illustrate the interface. They are not real observations, model outputs, validated findings or evidence of an intervention benefit. Surface temperature is separate from air temperature and UTCI.</p>
  </dialog>;
}

import type { Snapshot } from './StudyContext';
export function approvedStudyWindow(snapshot: Snapshot | null) {
  if (!snapshot) return 'Study approval metadata is loading.';
  if (!snapshot.approvedStudy?.length) return 'No study-window approval is recorded for this exact AOI version.';
  const windows = snapshot.approvedStudy.map(raw => {
    try {
      const value = JSON.parse(raw); const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      if (typeof value.startDate !== 'string' || typeof value.endDate !== 'string' || !Array.isArray(value.seasonMonths)) return 'Approved scope metadata is incomplete; inspect source evidence.';
      return `Approved scope ${value.startDate} to ${value.endDate}; season months ${value.seasonMonths.filter((m: unknown) => typeof m === 'number' && Number.isInteger(m) && m >= 1 && m <= 12).map((m: number) => months[m - 1]).join(', ')}.`;
    } catch { return 'Approved scope metadata cannot be read; inspect source evidence.'; }
  });
  return `${windows.join(' ')} Scope approval does not establish observational coverage or scientific validation.`;
}

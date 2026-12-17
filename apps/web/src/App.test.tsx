import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { SyntheticApp as App } from './App';
import { questions, readWorkspace, storageKey } from './data';
import { StatusNotice } from './StatusNotice';

describe('Synthetic study shell', () => {
  it('retains the selected area and scientific values across all questions and layers', async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.selectOptions(screen.getByLabelText('Selected area (synthetic)'), 'park');
    const navigation = screen.getByRole('navigation', { name: 'Six intelligence questions' });
    for (const [question] of questions) {
      await user.click(within(navigation).getByRole('button', { name: new RegExp(question.replace(/[?]/g, '\\?')) }));
      expect(screen.getByRole('heading', { name: question })).toBeVisible();
      expect(screen.getByLabelText('Selected area (synthetic)')).toHaveValue('park');
      expect(screen.getByTestId('metric-Surface temperature')).toHaveTextContent('36.4°C');
      expect(screen.getByText('SYNTHETIC DEMONSTRATION')).toBeVisible();
    }
    await user.click(within(screen.getByRole('group', { name: 'Map layers' })).getByRole('button', { name: 'Vegetation' }));
    await user.click(screen.getByRole('button', { name: 'Expert view' }));
    expect(screen.getByLabelText('Selected area (synthetic)')).toHaveValue('park');
    expect(screen.getByTestId('metric-Surface temperature')).toHaveTextContent('36.4°C');
    expect(screen.getByRole('complementary', { name: 'Scientific evidence' })).toBeVisible();
  });

  it('provides map alternatives, evidence and honest missing-data states', async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: 'Select Residential neighbourhood' }));
    expect(screen.getByLabelText('Selected area (synthetic)')).toHaveValue('residential');
    await user.click(screen.getByRole('button', { name: 'View evidence for Surface temperature' }));
    const dialog = screen.getByRole('dialog');
    expect(within(dialog).getByText('SYNTHETIC')).toBeVisible();
    expect(within(dialog).getByText('Pending · not scientifically validated')).toBeVisible();
    act(() => (dialog as HTMLDialogElement).close());
    await user.click(screen.getByRole('button', { name: 'Data & Science' }));
    expect(screen.getByText('No project datasets in this synthetic demo')).toBeVisible();
    expect(screen.getByText('SYNTHETIC DEMONSTRATION')).toBeVisible();
  });

  it('restores only valid synthetic workspace state and rejects malformed or real-project state', () => {
    localStorage.setItem(storageKey, JSON.stringify({ ...readWorkspace(), areaId: 'park', dataMode: 'REAL' }));
    expect(readWorkspace().areaId).toBe('commercial');
    localStorage.setItem(storageKey, '{interrupted');
    expect(readWorkspace().areaId).toBe('commercial');
    render(<App />);
    const saved = JSON.parse(localStorage.getItem(storageKey)!);
    expect(saved.dataMode).toBe('SYNTHETIC');
  });

  it.each(['loading', 'empty', 'error', 'partial'] as const)('exposes the %s state accessibly', kind => {
    render(<StatusNotice kind={kind} title="Data status">Observations are unavailable.</StatusNotice>);
    const notice = screen.getByRole(kind === 'error' ? 'alert' : 'status');
    expect(notice).toHaveTextContent('Observations are unavailable.');
    expect(notice).toHaveAttribute('aria-busy', kind === 'loading' ? 'true' : 'false');
  });
});

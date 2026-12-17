import { useState } from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { GisLayers } from './GisPanels';
import { initialLayers } from './gis';
vi.mock('./identity', () => ({ identity: { hasRealmRole: () => false }, accessToken: async () => 'synthetic-unit-token' }));
it('keeps analytical visibility, opacity and ordering when a basemap changes', async () => {
  function Consumer() {
    const [layers, change] = useState(initialLayers); const [basemap, chooseBasemap] = useState('offline-light');
    return <GisLayers {...{ layers, change, basemap, chooseBasemap }} available={l => l.id !== 'cover'} basemaps={['light', 'dark'].map(t => ({ id: `offline-${t}`, name: `Local ${t}`, kind: 'BACKGROUND', category: t as 'light' | 'dark', attribution: 'Synthetic unit fixture', license: 'Fixture', rightsConfirmed: true }))} search="" zoom={() => {}} />;
  }
  const u = userEvent.setup(); render(<Consumer />);
  expect(screen.getByRole('checkbox', { name: 'WorldCover 2021 historical context' })).toBeDisabled();
  await u.click(screen.getByRole('checkbox', { name: 'Thermal QA' }));
  const list = screen.getByRole('list', { name: 'Analytical layer ordering' });
  const qa = within(list).getByText('Thermal QA', { exact: true }).closest('li')!;
  await u.click(within(qa).getByText('Surface temperature · legend & controls')); await u.click(screen.getByRole('button', { name: 'Move Thermal QA up' }));
  await u.selectOptions(screen.getByRole('combobox', { name: 'Basemap' }), 'offline-dark');
  expect(screen.getByRole('checkbox', { name: 'Thermal QA' })).toBeChecked();
  const ordered = within(list).getAllByRole('listitem').map(item => item.querySelector('label')?.textContent);
  expect(ordered.indexOf('Thermal QA')).toBeLessThan(ordered.indexOf('LST raster'));
  expect(screen.getByRole('slider', { name: 'Thermal QA opacity' })).toHaveValue('1');
});

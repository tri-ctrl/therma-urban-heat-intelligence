import { beforeEach, expect, it } from 'vitest';
import { preferenceKey, readPreferences, writePreferences } from './mapPreferences';
beforeEach(() => localStorage.clear());
it('scopes references/display settings to member, project and AOI without credentials', () => {
  const key = preferenceKey('member', 'project', 'aoi');
  writePreferences(key, { selection: { thermal: 'stale-explicit-reference', token: 'never-retain' }, basemap: 'offline-dark', camera: { center: [54.4, 24.5], zoom: 14, bearing: 0, pitch: 0 } });
  expect(readPreferences(key).selection?.thermal).toBe('stale-explicit-reference'); expect(localStorage.getItem(key)).not.toContain('never-retain');
  expect(readPreferences(preferenceKey('outsider', 'project', 'aoi')).selection).toEqual({}); expect(readPreferences(preferenceKey('member', 'other-project', 'aoi')).camera).toBeUndefined();
});
it('rejects malformed/out-of-range state and restores only known layer IDs', () => {
  const key = preferenceKey('member', 'project', 'aoi');
  localStorage.setItem(key, JSON.stringify({ camera: { center: [999, 24], zoom: 99 }, leftWidth: -1, right: 'yes', basemap: 'https://unapproved.example', selection: { thermal: {}, optical: 'explicit-unavailable' }, layers: [{ id: 'urban', visible: true, opacity: .4 }, { id: 'urban', visible: false }, { id: 'invented-science', visible: true }], bearer: 'never-use' }));
  const state = readPreferences(key); expect(state.camera).toBeUndefined(); expect(state.basemap).toBeUndefined(); expect(state.leftWidth).toBeUndefined(); expect(state.right).toBeUndefined();
  expect(state.selection).toEqual({ optical: 'explicit-unavailable' }); expect(state.layers?.filter(l => l.id === 'urban')).toHaveLength(1); expect(state.layers?.[0].opacity).toBe(.4); expect(state.layers?.some(l => l.id === 'invented-science')).toBe(false);
});

import { render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import App from './App';
vi.mock('./ProjectWorkspace', () => ({ default: () => <main>Authenticated project workspace entry fixture</main> }));
afterEach(() => history.replaceState(null, '', '/'));
it('opens the actual project workspace by default', async () => {
  history.replaceState(null, '', '/'); render(<App />);
  expect(await screen.findByText('Authenticated project workspace entry fixture')).toBeVisible(); expect(screen.queryByText('SYNTHETIC DEMONSTRATION')).not.toBeInTheDocument();
});
it('requires explicit synthetic demo navigation', () => {
  history.replaceState(null, '', '/?demo=synthetic'); render(<App />); expect(screen.getByText('SYNTHETIC DEMONSTRATION')).toBeVisible();
});

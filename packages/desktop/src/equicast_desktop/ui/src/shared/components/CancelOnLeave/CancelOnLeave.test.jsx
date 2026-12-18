import { render } from '@testing-library/react';
import { MemoryRouter, useNavigate } from 'react-router-dom';
import { useEffect } from 'react';
import { afterEach, expect, it, vi } from 'vitest';
import { scheduleRead } from '../../../api/core/scheduler.js';
import { CancelOnLeave } from './CancelOnLeave.jsx';

afterEach(() => vi.restoreAllMocks());

function Go() {
  const navigate = useNavigate();
  useEffect(() => navigate('/next'), [navigate]);
  return null;
}

it('cancels a running read when the route changes', async () => {
  const read = scheduleRead(
    (signal) =>
      new Promise((_, reject) =>
        signal.addEventListener('abort', () => reject(new DOMException('', 'AbortError'))),
      ),
  ).catch((err) => err.name);
  render(
    <MemoryRouter>
      <CancelOnLeave />
      <Go />
    </MemoryRouter>,
  );
  expect(await read).toBe('AbortError');
});

it('cancels a running read as soon as the address changes, before the route commits', async () => {
  window.location.hash = '#/account';
  const read = scheduleRead(
    (signal) =>
      new Promise((_, reject) =>
        signal.addEventListener('abort', () => reject(new DOMException('', 'AbortError'))),
      ),
  ).catch((err) => err.name);
  render(
    <MemoryRouter>
      <CancelOnLeave />
    </MemoryRouter>,
  );
  window.location.hash = '#/holdings/AMD';
  window.dispatchEvent(new HashChangeEvent('hashchange'));
  expect(await read).toBe('AbortError');
});

it('keeps a read of the page that already opened when its address change is reported late', async () => {
  window.location.hash = '#/account';
  let aborted = false;
  render(
    <MemoryRouter initialEntries={['/dashboard']}>
      <CancelOnLeave />
    </MemoryRouter>,
  );
  // Started after mounting: StrictMode's extra mount cleanup would otherwise cancel it.
  const read = scheduleRead(
    (signal) =>
      new Promise((resolve) => {
        signal.addEventListener('abort', () => (aborted = true));
        setTimeout(() => resolve('done'), 10);
      }),
  );
  window.location.hash = '#/dashboard';
  window.dispatchEvent(new HashChangeEvent('hashchange'));
  expect(await read).toBe('done');
  expect(aborted).toBe(false);
});

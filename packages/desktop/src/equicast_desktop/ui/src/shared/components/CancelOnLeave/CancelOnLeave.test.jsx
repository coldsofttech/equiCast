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

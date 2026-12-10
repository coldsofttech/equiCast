import { afterEach, describe, expect, it, vi } from 'vitest';
import { listGoals, reorderGoals, setGoalArchived } from './index.js';

describe('goals api', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('calls the goal endpoints with the right method and body', async () => {
    const fetch = vi.fn(async () => new Response('[]', { status: 200 }));
    vi.stubGlobal('fetch', fetch);
    await listGoals();
    await reorderGoals([2, 1]);
    await setGoalArchived(3, false);
    const calls = fetch.mock.calls.map(([url, options]) => [String(url), options?.method]);
    expect(calls[0][0]).toMatch(/\/users\/me\/goals$/);
    expect(calls[1][0]).toMatch(/\/goals\/order$/);
    expect(fetch.mock.calls[1][1].body).toBe('{"ids":[2,1]}');
    expect(calls[2]).toEqual([expect.stringMatching(/\/goals\/3\/archive$/), 'DELETE']);
  });
});

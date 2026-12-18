import { afterEach, expect, it, vi } from 'vitest';
import { forgetReads, shareRead } from './dedupe.js';

afterEach(forgetReads);

/** A read that answers when told to, and records whether it was cancelled. */
function slowRead() {
  const state = { calls: 0, aborted: false, finish: () => {} };
  const run = (signal) =>
    new Promise((resolve) => {
      state.calls += 1;
      signal.addEventListener('abort', () => (state.aborted = true));
      state.finish = () => resolve({ n: 1 });
    });
  return { state, run };
}

it('runs one read for identical calls made together', async () => {
  const { state, run } = slowRead();
  const a = shareRead('k', run);
  const b = shareRead('k', run);
  state.finish();
  expect(await a).toEqual({ n: 1 });
  expect(await b).toEqual({ n: 1 });
  expect(state.calls).toBe(1);
});

it('runs a new read once the first has finished', async () => {
  const run = vi.fn().mockResolvedValue({ n: 1 });
  await shareRead('k', run);
  await shareRead('k', run);
  expect(run).toHaveBeenCalledTimes(2);
});

it('gives each caller its own copy of the answer', async () => {
  const { state, run } = slowRead();
  const a = shareRead('k', run);
  const b = shareRead('k', run);
  state.finish();
  expect(await a).not.toBe(await b);
});

it('keeps the read running while another caller still wants it', async () => {
  const { state, run } = slowRead();
  const stop = new AbortController();
  const a = shareRead('k', run, stop.signal).catch((err) => err.name);
  const b = shareRead('k', run);
  stop.abort();
  expect(await a).toBe('AbortError');
  expect(state.aborted).toBe(false);
  state.finish();
  expect(await b).toEqual({ n: 1 });
});

it('cancels the read when every caller has stopped', async () => {
  const { state, run } = slowRead();
  const stop = new AbortController();
  const a = shareRead('k', run, stop.signal).catch((err) => err.name);
  stop.abort();
  expect(await a).toBe('AbortError');
  expect(state.aborted).toBe(true);
});

it('starts fresh after reads are forgotten', async () => {
  const { state, run } = slowRead();
  shareRead('k', run).catch(() => {});
  forgetReads();
  shareRead('k', run).catch(() => {});
  expect(state.calls).toBe(2);
});

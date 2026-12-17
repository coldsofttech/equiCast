import { describe, expect, it } from 'vitest';
import config from '../../config/config.js';
import { leavePage, scheduleRead } from './scheduler.js';

/** A task that stays running until released. */
function hold() {
  /** @type {() => void} */
  let release = () => {};
  let started = false;
  const task = () => {
    started = true;
    return new Promise((resolve) => {
      release = () => resolve('done');
    });
  };
  return { task, release: () => release(), started: () => started };
}

describe('scheduleRead', () => {
  it('runs no more than the allowed number at once and starts the rest as they finish', async () => {
    const holds = Array.from({ length: config.api.maxBackgroundRequests + 1 }, hold);
    const results = holds.map(({ task }) => scheduleRead(task));
    expect(holds.filter((item) => item.started())).toHaveLength(config.api.maxBackgroundRequests);
    holds[0].release();
    await results[0];
    await Promise.resolve();
    expect(holds.at(-1)?.started()).toBe(true);
    holds.forEach((item) => item.release());
    await Promise.all(results);
  });

  it('cancels reads running or waiting when the page is left', async () => {
    const holds = Array.from({ length: config.api.maxBackgroundRequests + 1 }, hold);
    const results = holds.map(({ task }) => scheduleRead(task).catch((err) => err.name));
    leavePage();
    expect(await results.at(-1)).toBe('AbortError');
    expect(holds.at(-1)?.started()).toBe(false);
    holds.forEach((item) => item.release());
  });

  it('rejects at once when the caller already aborted', async () => {
    const controller = new AbortController();
    controller.abort();
    await expect(scheduleRead(() => Promise.resolve(1), controller.signal)).rejects.toMatchObject({
      name: 'AbortError',
    });
  });
});

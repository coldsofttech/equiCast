// Keeps the page's reads from filling the browser's connection limit (about six at once), which
// left a click or a save waiting behind a screenful of background calls.
import config from '../../config/config.js';
import { forgetReads } from './dedupe.js';

/** @typedef {{ start: () => void }} Waiting */

/** @type {Waiting[]} */
const waiting = [];
let active = 0;
let page = new AbortController();

function abortError() {
  return new DOMException('The request was cancelled.', 'AbortError');
}

/**
 * One signal that aborts when either does.
 * @param {AbortSignal | undefined} first
 * @param {AbortSignal} second
 */
function either(first, second) {
  if (!first) return second;
  const both = new AbortController();
  for (const signal of [first, second]) {
    if (signal.aborted) both.abort();
    else signal.addEventListener('abort', () => both.abort(), { once: true });
  }
  return both.signal;
}

function startNext() {
  while (active < config.api.maxBackgroundRequests && waiting.length > 0) waiting.shift()?.start();
}

/** Cancels every read of the page being left, running or still waiting for its turn. */
export function leavePage() {
  forgetReads();
  page.abort();
  page = new AbortController();
}

/**
 * Runs a read once fewer than the allowed number are running, leaving connections free for what
 * the user does. It is cancelled when the user leaves the page or the caller's signal aborts.
 * @template T
 * @param {(signal: AbortSignal) => Promise<T>} task
 * @param {AbortSignal} [callerSignal]
 * @returns {Promise<T>}
 */
export function scheduleRead(task, callerSignal) {
  const signal = either(callerSignal, page.signal);
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(abortError());
      return;
    }
    /** @type {Waiting} */
    const entry = {
      start() {
        active += 1;
        task(signal)
          .then(resolve, reject)
          .finally(() => {
            active -= 1;
            startNext();
          });
      },
    };
    signal.addEventListener(
      'abort',
      () => {
        const index = waiting.indexOf(entry);
        if (index < 0) return;
        waiting.splice(index, 1);
        reject(abortError());
      },
      { once: true },
    );
    waiting.push(entry);
    startNext();
  });
}

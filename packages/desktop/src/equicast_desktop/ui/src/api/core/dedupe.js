// Calls that ask for the same thing while one is already on its way share it, so two components
// loading the same data cost one request.

/** @typedef {{ controller: AbortController, promise: Promise<any>, listeners: number }} Shared */

/** @type {Map<string, Shared>} */
const shared = new Map();

function abortError() {
  return new DOMException('The request was cancelled.', 'AbortError');
}

/**
 * Forgets every call on its way, so what is asked next starts fresh. Used when the page is left
 * and after a save, so nothing joins a call that was cancelled or that predates a change.
 */
export function forgetReads() {
  shared.clear();
}

/**
 * Runs a read, or joins the identical one already running. The read stops only when every caller
 * that joined it has stopped.
 * @template T
 * @param {string} key What makes two reads identical.
 * @param {(signal: AbortSignal) => Promise<T>} run
 * @param {AbortSignal} [callerSignal]
 * @returns {Promise<T>}
 */
export function shareRead(key, run, callerSignal) {
  if (callerSignal?.aborted) return Promise.reject(abortError());
  let entry = shared.get(key);
  const first = !entry;
  if (!entry) {
    const controller = new AbortController();
    const promise = run(controller.signal);
    const created = { controller, promise, listeners: 0 };
    entry = created;
    shared.set(key, created);
    const forget = () => {
      if (shared.get(key) === created) shared.delete(key);
    };
    promise.then(forget, forget);
  }
  const joined = entry;
  joined.listeners += 1;
  return new Promise((resolve, reject) => {
    let done = false;
    const leave = () => {
      if (done) return;
      done = true;
      callerSignal?.removeEventListener('abort', onAbort);
    };
    function onAbort() {
      if (done) return;
      leave();
      joined.listeners -= 1;
      if (joined.listeners === 0) {
        if (shared.get(key) === joined) shared.delete(key);
        joined.controller.abort();
      }
      reject(abortError());
    }
    callerSignal?.addEventListener('abort', onAbort, { once: true });
    joined.promise.then(
      // Each caller owns its copy, so one changing the answer cannot change another's.
      (value) => {
        if (done) return;
        leave();
        resolve(first ? value : structuredClone(value));
      },
      (err) => {
        if (done) return;
        leave();
        reject(err);
      },
    );
  });
}

// Asks again while an answer says the market data behind it is not stored yet (`pending`).
import config from '../../config/config.js';

/**
 * Wait for a number of milliseconds.
 * @param {number} ms
 * @returns {Promise<void>}
 */
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Call `send` until its answer is no longer `pending`, up to the configured number of tries. The
 * market data is fetched in the background, so a later call finds more of it; once the tries are
 * used up the last, partial answer is returned. A failed call is not retried.
 * @template {{pending?: boolean}} T
 * @param {() => Promise<T>} send
 * @param {number} [delayMs] Wait between tries.
 * @param {number} [maxTries] Most calls made.
 * @returns {Promise<T>}
 */
export async function untilStored(
  send,
  delayMs = config.polling.pricesRetryMs,
  maxTries = config.polling.pricesMaxRetries,
) {
  let body = await send();
  for (let tries = 1; body.pending && tries < maxTries; tries += 1) {
    await wait(delayMs);
    body = await send();
  }
  return body;
}

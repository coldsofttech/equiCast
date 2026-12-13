// Sends the UI's problems to the API, which writes them to api.log. The browser cannot write to
// disk. Only warnings and errors are sent; `info` is for the browser console while developing.

import { onRequestFailed } from '../api/core/index.js';
import { postLog } from '../api/logs/index.js';
import config from '../config/config.json';

const WARNING_LEVEL = 'WARNING';
const ERROR_LEVEL = 'ERROR';
const MAX_MESSAGE = config.logging.maxMessageLength;
const MAX_STACK = config.logging.maxStackLength;
const REPEAT_SECONDS = config.logging.repeatWindowSeconds;

/** @type {Map<string, number>} when each message was last sent, so a loop cannot flood the log */
const recent = new Map();

const dev = Boolean(import.meta.env?.DEV);

/**
 * @param {'warn' | 'error'} kind
 * @param {string} message
 * @param {{source?: string, error?: unknown}} [details]
 */
function ship(kind, message, details = {}) {
  const isError = kind === 'error';
  if (dev) (isError ? console.error : console.warn)(message, details.error ?? '');
  const key = `${kind}:${message}`;
  const now = Date.now();
  if (now - (recent.get(key) ?? 0) < REPEAT_SECONDS * 1000) return;
  recent.set(key, now);
  const stack = details.error instanceof Error ? details.error.stack : undefined;
  const entry = {
    level: isError ? ERROR_LEVEL : WARNING_LEVEL,
    message: String(message).slice(0, MAX_MESSAGE) || '(no message)',
    source: details.source,
    stack: stack?.slice(0, MAX_STACK),
  };
  postLog(entry).catch(() => {
    // The API is down, so the UI does not work anyway; there is no offline buffer.
  });
}

export const logger = {
  /** @param {string} message @param {{source?: string, error?: unknown}} [details] */
  error: (message, details) => ship('error', message, details),
  /** @param {string} message @param {{source?: string, error?: unknown}} [details] */
  warn: (message, details) => ship('warn', message, details),
  /** @param {string} message */
  info: (message) => {
    if (dev) console.info(message);
  },
};

/** Logs errors nobody caught and promises nobody handled. Call it once at start-up. */
export function installGlobalHandlers() {
  onRequestFailed(({ method, endpoint, status }) => {
    const log = status >= 500 || status === 0 ? logger.error : logger.warn;
    log(`API call failed: ${method} ${endpoint} -> ${status || 'no answer'}`, { source: 'api' });
  });
  window.addEventListener('error', (event) => {
    logger.error(event.message || 'Uncaught error', {
      source: 'window.onerror',
      error: event.error,
    });
  });
  window.addEventListener('unhandledrejection', (event) => {
    const reason = event.reason;
    logger.error(reason instanceof Error ? reason.message : 'Unhandled promise rejection', {
      source: 'unhandledrejection',
      error: reason,
    });
  });
}

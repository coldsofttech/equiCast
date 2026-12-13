// Calls to the logs endpoints.
import { apiUrl, request } from '../core/api.js';

/**
 * Sends one UI log entry. Not through request(): a failing log call must not report itself.
 * @param {{level: string, message: string, source?: string, stack?: string}} entry
 */
export async function postLog(entry) {
  await fetch(apiUrl('/logs'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(entry),
  });
}

/** The level the app logs at, and the levels that can be chosen. */
export const getLogLevel = () => request('/logs/level');

/** @param {'WARNING' | 'INFO' | 'DEBUG'} level */
export const setLogLevel = (level) =>
  request('/logs/level', { method: 'PUT', body: JSON.stringify({ level }) });

/** Deletes the log files' backups and empties the active ones. */
export const deleteLogs = () => request('/logs', { method: 'DELETE' });

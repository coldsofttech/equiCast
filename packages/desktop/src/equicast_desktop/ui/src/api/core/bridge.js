// Calls to the native actions registered in Python.
import { request } from './api.js';

/** Native action registered in Python: returns the app name and version. */
export async function appInfo() {
  const body = await request('/api/bridge/app_info', { method: 'POST', body: '{}' });
  if (!body.available) throw new Error(body.reason || 'Not available here');
  return body.result;
}

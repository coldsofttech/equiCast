import { describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  getPieHoldingIcons,
  getPieInfo,
  getPieMetricDetails,
  getPieMetrics,
  listPieHoldingQuantities,
} from './pieView.js';

vi.mock('../core/api.js', () => ({ request: vi.fn(() => Promise.resolve({})) }));

describe('pie view calls', () => {
  it.each([
    ['info', () => getPieInfo(3, 4), '/users/me/accounts/3/pies/4/info'],
    ['metrics', () => getPieMetrics(3, 4), '/users/me/accounts/3/pies/4/metrics'],
    ['details', () => getPieMetricDetails(3, 4), '/users/me/accounts/3/pies/4/metrics/details'],
    [
      'quantities',
      () => listPieHoldingQuantities(3, 4),
      '/users/me/accounts/3/pies/4/holdings/quantities',
    ],
    ['icons', () => getPieHoldingIcons(3, 4), '/users/me/accounts/3/pies/4/holding-icons'],
  ])('asks for the %s', async (_name, call, path) => {
    await call();
    expect(request).toHaveBeenCalledWith(path);
  });
});

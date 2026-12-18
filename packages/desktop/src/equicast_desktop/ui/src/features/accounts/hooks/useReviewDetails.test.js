import { renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../../../api/instruments/instruments.js';
import { useReviewDetails } from './useReviewDetails.js';

vi.mock('../../../api/instruments/instruments.js', () => ({
  getInstruments: vi.fn(),
  getStats: vi.fn(),
}));

const INSTRUMENTS = [{ symbol: 'VFIAX', name: 'Vanguard 500', instrument_type: 'Mutual Fund' }];

describe('useReviewDetails', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('has the name and type of the preview before any lookup answers', () => {
    api.getInstruments.mockReturnValue(new Promise(() => {}));
    api.getStats.mockReturnValue(new Promise(() => {}));

    const { result } = renderHook(() => useReviewDetails(['VFIAX'], INSTRUMENTS));

    expect(result.current.VFIAX).toMatchObject({ name: 'Vanguard 500', type: 'MUTUALFUND' });
  });

  it('adds the icon when it is looked up, without waiting for the figures', async () => {
    api.getInstruments.mockResolvedValue({
      instruments: [{ symbol: 'VFIAX', icon_url: '/icon' }],
    });
    api.getStats.mockReturnValue(new Promise(() => {}));

    const { result } = renderHook(() => useReviewDetails(['VFIAX'], INSTRUMENTS));

    await waitFor(() => expect(result.current.VFIAX.icon).toBe('/icon'));
    expect(result.current.VFIAX.name).toBe('Vanguard 500');
  });
});

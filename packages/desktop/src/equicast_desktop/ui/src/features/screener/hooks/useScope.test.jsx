import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import {
  getScreenerScope,
  getScreenerScopeOptions,
  previewScreenerScope,
  saveScreenerScope,
} from '../../../api/screener/index.js';
import { useScope } from './useScope.js';

vi.mock('../../../api/screener/index.js', () => ({
  getScreenerScope: vi.fn(),
  getScreenerScopeOptions: vi.fn(),
  previewScreenerScope: vi.fn(),
  saveScreenerScope: vi.fn(),
}));

const SCOPE = {
  everything: false,
  rules: [{ field: 'region', values: ['us'] }],
  limit: 3000,
  growth_years: 1,
  saved: true,
};
const OPTIONS = { total: 10, details_ready: true, fields: [] };
const IMPACT = { total: 10, in_scope: 4, to_download: 2, seconds: 1 };

// The hook waits out the debounce before previewing, so give each wait room for it.
const SETTLE = { timeout: 3000 };

describe('useScope', () => {
  beforeEach(() => {
    vi.mocked(getScreenerScope).mockReset().mockResolvedValue(SCOPE);
    vi.mocked(getScreenerScopeOptions).mockReset().mockResolvedValue(OPTIONS);
    vi.mocked(previewScreenerScope).mockReset().mockResolvedValue(IMPACT);
    vi.mocked(saveScreenerScope).mockReset().mockResolvedValue(SCOPE);
  });

  it('loads the saved scope and the choices, then previews what it covers', async () => {
    const { result } = renderHook(() => useScope());

    await waitFor(() => expect(result.current.impact).toEqual(IMPACT), SETTLE);
    expect(result.current.options).toEqual(OPTIONS);
    expect(result.current.draft?.limit).toBe(3000);
    expect(result.current.draft?.rules).toEqual([{ id: 0, field: 'region', values: ['us'] }]);
    expect(previewScreenerScope).toHaveBeenCalledWith({
      everything: false,
      rules: [{ field: 'region', values: ['us'] }],
      limit: 3000,
      growth_years: 1,
    });
  });

  it('shows why the scope could not be loaded', async () => {
    vi.mocked(getScreenerScope).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useScope());

    await waitFor(() => expect(result.current.error).toBe('offline'));
    expect(result.current.draft).toBeNull();
  });

  it('edits the draft and previews it again', async () => {
    const { result } = renderHook(() => useScope());
    await waitFor(() => expect(result.current.draft).not.toBeNull());

    act(() => result.current.setEverything(true));
    act(() => result.current.setLimit(null));
    act(() => result.current.addRule('type'));
    const added = result.current.draft?.rules[1];
    act(() => result.current.updateRule(added?.id ?? -1, { values: ['ETF'] }));

    expect(result.current.draft).toMatchObject({
      everything: true,
      limit: null,
      rules: [{ field: 'region' }, { field: 'type', values: ['ETF'] }],
    });
    await waitFor(
      () =>
        expect(previewScreenerScope).toHaveBeenLastCalledWith({
          everything: true,
          limit: null,
          growth_years: 1,
          rules: [
            { field: 'region', values: ['us'] },
            { field: 'type', values: ['ETF'] },
          ],
        }),
      SETTLE,
    );
    act(() => result.current.removeRule(added?.id ?? -1));
    expect(result.current.draft?.rules).toHaveLength(1);
  });

  it('saves the draft and says whether it worked', async () => {
    const { result } = renderHook(() => useScope());
    await waitFor(() => expect(result.current.draft).not.toBeNull());

    let saved = false;
    await act(async () => {
      saved = await result.current.save();
    });

    expect(saved).toBe(true);
    expect(saveScreenerScope).toHaveBeenCalledWith({
      everything: false,
      rules: [{ field: 'region', values: ['us'] }],
      limit: 3000,
      growth_years: 1,
    });
  });

  it('keeps the error of a save that failed', async () => {
    vi.mocked(saveScreenerScope).mockRejectedValue(new Error('refused'));
    const { result } = renderHook(() => useScope());
    await waitFor(() => expect(result.current.draft).not.toBeNull());

    let saved = true;
    await act(async () => {
      saved = await result.current.save();
    });

    expect(saved).toBe(false);
    expect(result.current.error).toBe('refused');
  });

  it('saves nothing before the scope has loaded', async () => {
    vi.mocked(getScreenerScope).mockReturnValue(new Promise(() => {}));
    const { result } = renderHook(() => useScope());

    let saved = true;
    await act(async () => {
      saved = await result.current.save();
    });

    expect(saved).toBe(false);
    expect(saveScreenerScope).not.toHaveBeenCalled();
  });
});

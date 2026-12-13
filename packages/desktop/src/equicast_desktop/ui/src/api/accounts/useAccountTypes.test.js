import { StrictMode, createElement } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { settingsOptions } from '../settings/settings.js';
import { useAccountTypes } from './useAccountTypes.js';

vi.mock('../settings/settings.js', () => ({ settingsOptions: vi.fn() }));

/** @param {{ children: import('react').ReactNode }} props */
const wrapper = ({ children }) => createElement(StrictMode, null, children);

const accountTypes = [
  { code: 'ISA', name: 'Individual Savings Account' },
  { code: 'GIA', name: 'General Investment Account' },
];

describe('useAccountTypes', () => {
  beforeEach(() => {
    vi.mocked(settingsOptions).mockReset();
  });

  it('is empty until the account types have loaded', async () => {
    vi.mocked(settingsOptions).mockResolvedValue({ account_types: accountTypes });
    const { result } = renderHook(() => useAccountTypes(), { wrapper });
    expect(result.current).toEqual([]);
    await waitFor(() => expect(result.current).toEqual(accountTypes));
  });

  it('stays empty when the options cannot be loaded', async () => {
    vi.mocked(settingsOptions).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useAccountTypes(), { wrapper });
    await waitFor(() => expect(settingsOptions).toHaveBeenCalled());
    expect(result.current).toEqual([]);
  });

  it('ignores a response that arrives after it unmounted', async () => {
    /** @type {(options: { account_types: typeof accountTypes }) => void} */
    let resolve = () => {};
    vi.mocked(settingsOptions).mockReturnValue(
      new Promise((r) => {
        resolve = r;
      }),
    );
    const { result, unmount } = renderHook(() => useAccountTypes());
    unmount();
    resolve({ account_types: accountTypes });
    await Promise.resolve();
    expect(result.current).toEqual([]);
  });
});

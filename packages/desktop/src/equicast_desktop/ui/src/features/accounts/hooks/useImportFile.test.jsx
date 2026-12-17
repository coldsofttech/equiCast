import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { previewImport } from '../../../api/accounts/index.js';
import { useImportFile } from './useImportFile.js';

const navigate = vi.hoisted(() => vi.fn());
vi.mock('react-router-dom', () => ({ useNavigate: () => navigate }));
vi.mock('../../../api/accounts/index.js', () => ({ previewImport: vi.fn() }));
vi.mock('../../../utils/countEntries.js', () => ({ countEntries: () => 7 }));

const account = { id: 4, name: 'ISA' };

/** @param {string} content */
const file = (content, name = 'trades.csv') => ({ name, text: () => Promise.resolve(content) });

/** @param {any} hook @param {any} chosen */
const choose = (hook, chosen) =>
  act(async () => {
    await hook.inputProps.onChange({ target: { files: chosen ? [chosen] : [], value: 'x' } });
  });

beforeEach(() => {
  navigate.mockReset();
  vi.mocked(previewImport).mockReset();
  vi.stubGlobal('crypto', { randomUUID: () => 'run-1' });
});

describe('useImportFile', () => {
  it('asks for the kind of file, then opens the file chooser', () => {
    const { result } = renderHook(() => useImportFile());
    const click = vi.fn();
    result.current.inputProps.ref.current = /** @type {any} */ ({ click });
    act(() => result.current.start(account));
    expect(result.current.pickerProps.open).toBe(true);
    act(() => result.current.pickerProps.onSelect('trading212'));
    expect(result.current.pickerProps.open).toBe(false);
    expect(click).toHaveBeenCalledOnce();
  });

  it('can cancel the kind picker', () => {
    const { result } = renderHook(() => useImportFile());
    act(() => result.current.start(account));
    act(() => result.current.pickerProps.onClose());
    expect(result.current.pickerProps.open).toBe(false);
  });

  it('previews the file and opens the review page', async () => {
    const preview = { instruments: [{ symbol: 'AAPL' }] };
    vi.mocked(previewImport).mockResolvedValue(preview);
    const { result } = renderHook(() => useImportFile());
    act(() => result.current.start(account));
    act(() => result.current.pickerProps.onSelect('trading212'));
    await choose(result.current, file('a,b'));
    expect(previewImport).toHaveBeenCalledWith(
      4,
      { source: 'trading212', content: 'a,b', progress_id: 'run-1' },
      expect.any(AbortSignal),
    );
    expect(navigate).toHaveBeenCalledWith('/import/review', {
      state: { preview, accountId: 4, accountName: 'ISA', fileName: 'trades.csv' },
    });
    expect(result.current.progressProps.run).toBeNull();
  });

  it.each([
    ['Date,Type,Ticker', 'trades'],
    ['\uFEFFticker,quantity', 'average_price'],
  ])('reads a generic file with header %j as %s', async (header, source) => {
    vi.mocked(previewImport).mockResolvedValue({ instruments: [1] });
    const { result } = renderHook(() => useImportFile());
    act(() => result.current.start(account));
    act(() => result.current.pickerProps.onSelect('generic'));
    await choose(result.current, file(`${header}\n1,2`));
    expect(vi.mocked(previewImport).mock.calls[0][1].source).toBe(source);
  });

  it('says when the file has nothing to import', async () => {
    vi.mocked(previewImport).mockResolvedValue({ instruments: [], skipped: { dividend: 2 } });
    const { result } = renderHook(() => useImportFile());
    act(() => result.current.start(account));
    act(() => result.current.pickerProps.onSelect('auto'));
    await choose(result.current, file('x'));
    expect(navigate).not.toHaveBeenCalled();
    expect(result.current.progressProps.run).toMatchObject({
      outcome: 'empty',
      message: 'The file has no trades or positions to import. It only has: 2 dividend.',
    });
    expect(result.current.busy).toBe(false);
  });

  it('shows the error of a failed preview, capitalised', async () => {
    vi.mocked(previewImport).mockRejectedValue(new Error('bad header'));
    const { result } = renderHook(() => useImportFile());
    act(() => result.current.start(account));
    act(() => result.current.pickerProps.onSelect('auto'));
    await choose(result.current, file('x'));
    expect(result.current.progressProps.run).toMatchObject({
      outcome: 'error',
      message: 'Bad header',
    });
  });

  it('is busy while the preview runs and can be closed', async () => {
    vi.mocked(previewImport).mockReturnValue(new Promise(() => {}));
    const { result } = renderHook(() => useImportFile());
    act(() => result.current.start(account));
    act(() => result.current.pickerProps.onSelect('auto'));
    await act(async () => {
      void result.current.inputProps.onChange(
        /** @type {any} */ ({ target: { files: [file('x')], value: 'x' } }),
      );
    });
    await waitFor(() => expect(result.current.busy).toBe(true));
    act(() => result.current.progressProps.onClose());
    expect(result.current.progressProps.run).toBeNull();
    expect(navigate).not.toHaveBeenCalled();
  });

  it('ignores a cancelled file chooser', async () => {
    const { result } = renderHook(() => useImportFile());
    act(() => result.current.start(account));
    await choose(result.current, null);
    expect(previewImport).not.toHaveBeenCalled();
  });
});

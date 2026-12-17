import { describe, expect, it, vi } from 'vitest';
import { untilStored } from './pending.js';

describe('untilStored', () => {
  it('returns an answer that is not pending at once', async () => {
    const send = vi.fn().mockResolvedValue({ total: 1 });
    expect(await untilStored(send, 0, 3)).toEqual({ total: 1 });
    expect(send).toHaveBeenCalledTimes(1);
  });

  it('asks again until the data is stored', async () => {
    const send = vi
      .fn()
      .mockResolvedValueOnce({ pending: true })
      .mockResolvedValueOnce({ pending: false, total: 2 });
    expect(await untilStored(send, 0, 5)).toEqual({ pending: false, total: 2 });
    expect(send).toHaveBeenCalledTimes(2);
  });

  it('gives back the partial answer when the tries run out', async () => {
    const send = vi.fn().mockResolvedValue({ pending: true, total: 3 });
    expect(await untilStored(send, 0, 3)).toEqual({ pending: true, total: 3 });
    expect(send).toHaveBeenCalledTimes(3);
  });

  it('does not retry a failed call', async () => {
    const send = vi.fn().mockRejectedValue(new Error('down'));
    await expect(untilStored(send, 0, 3)).rejects.toThrow('down');
    expect(send).toHaveBeenCalledTimes(1);
  });
});

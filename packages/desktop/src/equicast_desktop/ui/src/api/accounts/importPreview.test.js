import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { importProgress, previewImport } from './importPreview.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('importPreview', () => {
  it('posts the file and passes the abort signal', async () => {
    const file = { source: 't212', content: 'a,b', progress_id: 'p1' };
    const { signal } = new AbortController();
    await previewImport(3, file, signal);
    expect(request).toHaveBeenCalledWith('/users/me/accounts/3/imports', {
      method: 'POST',
      body: JSON.stringify(file),
      signal,
    });
  });

  it('reads the progress of a running preview', async () => {
    await importProgress('p1');
    expect(request).toHaveBeenCalledWith('/users/me/import-progress/p1');
  });
});

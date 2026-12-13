import { act, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { removeLicense } from '../../../api/license/index.js';
import { useLicenseType } from '../../../hooks/useLicenseType.js';
import { LicenseProvider } from './LicenseProvider.jsx';

function Type() {
  return <p>{useLicenseType() ?? 'none'}</p>;
}

const answer = (body) =>
  Promise.resolve(
    new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } }),
  );

describe('LicenseProvider', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shares the license type and follows its removal', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url, options) => answer({ type: options?.method === 'DELETE' ? null : 'trial' })),
    );
    render(
      <LicenseProvider>
        <Type />
      </LicenseProvider>,
    );
    expect(await screen.findByText('trial')).toBeTruthy();
    await act(() => removeLicense());
    expect(screen.getByText('none')).toBeTruthy();
  });
});

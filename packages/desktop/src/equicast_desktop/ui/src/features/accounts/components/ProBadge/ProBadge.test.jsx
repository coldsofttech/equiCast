import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { LicenseContext } from '../../../../hooks/useLicenseType.js';
import { ProBadge } from './ProBadge.jsx';

const show = (type, badge) =>
  render(<LicenseContext.Provider value={type}>{badge}</LicenseContext.Provider>);

describe('ProBadge', () => {
  it('says Pro on a locked part, whatever the license', () => {
    show('pro', <ProBadge locked />);
    expect(screen.getByText('Pro')).toBeTruthy();
  });

  it('says Pro during a trial, or shows only the icon in small places', () => {
    show('trial', <ProBadge />);
    expect(screen.getByText('Pro')).toBeTruthy();
    show('trial', <ProBadge compact />);
    expect(screen.getByRole('img', { name: 'Pro, included in your trial' })).toBeTruthy();
  });

  it('shows nothing with Pro', () => {
    const { container } = show('pro', <ProBadge />);
    expect(container.firstChild).toBeNull();
  });
});

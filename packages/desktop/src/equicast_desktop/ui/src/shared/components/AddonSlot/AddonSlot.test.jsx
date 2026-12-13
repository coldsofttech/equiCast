import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { AddonSlot } from './AddonSlot.jsx';
import { useAddon } from './useAddon.js';

vi.mock('./useAddon.js', () => ({ useAddon: vi.fn() }));

describe('AddonSlot', () => {
  it('shows the fallback without an add-on', () => {
    vi.mocked(useAddon).mockReturnValue(null);

    render(<AddonSlot slot="settings" props={{}} fallback={<p>Free</p>} />);

    expect(screen.getByText('Free')).toBeInTheDocument();
  });

  it('shows the add-on in place of the fallback and removes it afterwards', async () => {
    const unmount = vi.fn();
    const mount = (element) => {
      element.textContent = 'From the add-on';
      return { update: vi.fn(), unmount };
    };
    vi.mocked(useAddon).mockReturnValue({ contract: 1, mount });

    const view = render(<AddonSlot slot="settings" props={{}} fallback={<p>Free</p>} />);

    expect(screen.getByText('From the add-on')).toBeInTheDocument();
    expect(screen.queryByText('Free')).not.toBeInTheDocument();
    view.unmount();
    await waitFor(() => expect(unmount).toHaveBeenCalled());
  });
});

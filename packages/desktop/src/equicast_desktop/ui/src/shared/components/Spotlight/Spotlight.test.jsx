import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Spotlight } from './Spotlight.jsx';

vi.mock('../../../api/market-sync', () => ({
  holdMarketSyncForSearch: vi.fn(() => Promise.resolve()),
}));

function renderSpotlight(props = {}) {
  const onClose = vi.fn();
  const utils = render(
    <Spotlight open label="Search" onClose={onClose} {...props}>
      <input aria-label="Query" />
    </Spotlight>,
  );
  return { onClose, ...utils };
}

describe('Spotlight', () => {
  it('renders nothing when closed', () => {
    renderSpotlight({ open: false });
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('shows a labelled dialog with its children when open', () => {
    renderSpotlight();
    expect(screen.getByRole('dialog', { name: 'Search' })).toBeInTheDocument();
    expect(screen.getByLabelText('Query')).toBeInTheDocument();
  });

  it('renders on the document body', () => {
    const { container } = renderSpotlight();
    expect(container).toBeEmptyDOMElement();
    expect(document.body).toContainElement(screen.getByRole('dialog'));
  });

  it('focuses the input when opened', () => {
    renderSpotlight();
    expect(screen.getByLabelText('Query')).toHaveFocus();
  });

  it('closes on Escape', async () => {
    const { onClose } = renderSpotlight();
    await userEvent.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('does not close on Escape when closed', async () => {
    const { onClose } = renderSpotlight({ open: false });
    await userEvent.keyboard('{Escape}');
    expect(onClose).not.toHaveBeenCalled();
  });

  it('closes when the backdrop is clicked but not the panel', async () => {
    const { onClose } = renderSpotlight();
    await userEvent.click(screen.getByLabelText('Query'));
    expect(onClose).not.toHaveBeenCalled();

    await userEvent.click(/** @type {HTMLElement} */ (screen.getByRole('dialog').parentElement));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('gives focus back to the opener when closed', () => {
    /** @param {{ open: boolean }} props */
    function Harness({ open }) {
      return (
        <>
          <button>Open</button>
          <Spotlight open={open} label="Search" onClose={() => {}}>
            <input aria-label="Query" />
          </Spotlight>
        </>
      );
    }
    const { rerender } = render(<Harness open={false} />);
    const opener = screen.getByRole('button', { name: 'Open' });
    opener.focus();

    rerender(<Harness open />);
    expect(screen.getByLabelText('Query')).toHaveFocus();

    rerender(<Harness open={false} />);
    expect(opener).toHaveFocus();
  });

  it('has no accessibility violations', async () => {
    renderSpotlight();
    expect(await axe(document.body)).toHaveNoViolations();
  });
});

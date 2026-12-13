import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SortHeader } from './SortHeader.jsx';

/** @param {Record<string, any>} [props] */
function setup(props = {}) {
  const onSort = vi.fn();
  const view = render(
    <table>
      <thead>
        <tr>
          <SortHeader
            id="price"
            sort={{ key: 'symbol', ascending: true }}
            onSort={onSort}
            {...props}
          >
            Price
          </SortHeader>
        </tr>
      </thead>
    </table>,
  );
  return { onSort, ...view };
}

describe('SortHeader', () => {
  it('renders a column header with a sort button and has no accessibility violations', async () => {
    const { container } = setup();
    expect(screen.getByRole('columnheader')).toHaveAttribute('scope', 'col');
    expect(screen.getByRole('button', { name: 'Price' })).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('asks to sort by its own id when clicked', async () => {
    const { onSort } = setup();
    await userEvent.click(screen.getByRole('button', { name: 'Price' }));
    expect(onSort).toHaveBeenCalledWith('price');
  });

  it('is not sorted when another column is', () => {
    setup();
    expect(screen.getByRole('columnheader')).toHaveAttribute('aria-sort', 'none');
    expect(screen.getByRole('button')).toHaveTextContent(/^Price$/);
  });

  it('shows an ascending sort', () => {
    setup({ sort: { key: 'price', ascending: true } });
    expect(screen.getByRole('columnheader')).toHaveAttribute('aria-sort', 'ascending');
    expect(screen.getByRole('button')).toHaveTextContent('Price▲');
  });

  it('shows a descending sort', () => {
    setup({ sort: { key: 'price', ascending: false } });
    expect(screen.getByRole('columnheader')).toHaveAttribute('aria-sort', 'descending');
    expect(screen.getByRole('button')).toHaveTextContent('Price▼');
  });

  it('keeps the arrow out of the accessible name', () => {
    setup({ sort: { key: 'price', ascending: true } });
    expect(screen.getByRole('button', { name: 'Price' })).toBeInTheDocument();
  });

  it('adds the alignment and extra classes to the header', () => {
    setup({ align: 'num', className: 'screener-cagr' });
    expect(screen.getByRole('columnheader')).toHaveClass('num', 'screener-cagr');
  });

  it('has no class when none is given', () => {
    setup();
    expect(screen.getByRole('columnheader').className).toBe('');
  });
});

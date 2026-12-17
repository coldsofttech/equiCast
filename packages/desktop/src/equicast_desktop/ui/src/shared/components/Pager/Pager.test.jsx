import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { Pager } from './Pager.jsx';

describe('Pager', () => {
  it('shows nothing for a single page', () => {
    const { container } = render(<Pager page={0} pages={1} onPage={() => {}} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('goes to the next and previous page', () => {
    const onPage = vi.fn();
    render(<Pager page={1} pages={3} onPage={onPage} />);
    expect(screen.getByText('Page 2 of 3')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    fireEvent.click(screen.getByRole('button', { name: 'Previous' }));
    expect(onPage).toHaveBeenNthCalledWith(1, 2);
    expect(onPage).toHaveBeenNthCalledWith(2, 0);
  });

  it('offers the rows per page and reports the choice', () => {
    const onPageSize = vi.fn();
    render(<Pager page={0} pages={2} onPage={() => {}} pageSize={25} onPageSize={onPageSize} />);
    const select = screen.getByRole('combobox', { name: 'Rows per page' });
    expect(
      within(select)
        .getAllByRole('option')
        .map((o) => o.textContent),
    ).toEqual(['5', '10', '25', '50', '100']);
    fireEvent.change(select, { target: { value: '50' } });
    expect(onPageSize).toHaveBeenCalledWith(50);
  });

  it('stays on one page when a larger size is picked, so the size can be changed back', () => {
    render(<Pager page={0} pages={1} onPage={() => {}} pageSize={100} onPageSize={() => {}} />);
    expect(screen.getByRole('combobox', { name: 'Rows per page' })).toBeInTheDocument();
  });

  it('disables Previous on the first page and Next on the last', () => {
    const { rerender } = render(<Pager page={0} pages={2} onPage={() => {}} />);
    expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled();
    rerender(<Pager page={1} pages={2} onPage={() => {}} />);
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
  });
});

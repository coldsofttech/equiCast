import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PageSizeSelect } from './PageSizeSelect.jsx';

describe('PageSizeSelect', () => {
  it('offers the page sizes and reports a change', async () => {
    const onChange = vi.fn();
    render(<PageSizeSelect value="25" onChange={onChange} />);
    const select = screen.getByLabelText('Page size');
    expect(select).toHaveValue('25');
    await userEvent.selectOptions(select, '50');
    expect(onChange).toHaveBeenCalled();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<PageSizeSelect value="25" onChange={() => {}} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});

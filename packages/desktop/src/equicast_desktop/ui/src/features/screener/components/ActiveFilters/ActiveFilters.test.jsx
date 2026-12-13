import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ActiveFilters } from './ActiveFilters.jsx';

const CHIPS = [
  { field: 'region', label: 'Region: Canada' },
  { field: 'priceMin', label: 'Price from 5' },
];

describe('ActiveFilters', () => {
  it('shows nothing when no filter is in use', () => {
    const { container } = render(<ActiveFilters chips={[]} onChange={vi.fn()} onReset={vi.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('removes one filter from its chip and clears them all, with no accessibility violations', async () => {
    const onChange = vi.fn();
    const onReset = vi.fn();
    const { container } = render(
      <ActiveFilters chips={CHIPS} onChange={onChange} onReset={onReset} />,
    );
    expect(await axe(container)).toHaveNoViolations();

    await userEvent.click(screen.getByRole('button', { name: 'Remove filter Price from 5' }));
    expect(onChange).toHaveBeenCalledWith('priceMin', '');
    await userEvent.click(screen.getByRole('button', { name: 'Clear all' }));
    expect(onReset).toHaveBeenCalledTimes(1);
  });
});

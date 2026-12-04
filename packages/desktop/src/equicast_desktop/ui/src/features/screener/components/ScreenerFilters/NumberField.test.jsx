import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { NumberField } from './NumberField.jsx';

/** @param {Record<string, string>} [filters] */
function setup(filters = { priceMin: '' }) {
  const onChange = vi.fn();
  const view = render(
    <NumberField label="Price from" field="priceMin" filters={filters} onChange={onChange} />,
  );
  return { onChange, ...view };
}

describe('NumberField', () => {
  it('labels a number input', async () => {
    const { container } = setup();
    const input = screen.getByRole('spinbutton', { name: 'Price from' });
    expect(input).toHaveAttribute('step', 'any');
    expect(input).toHaveAttribute('inputmode', 'decimal');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows the value of its own field', () => {
    setup({ priceMin: '12.5', priceMax: '99' });
    expect(screen.getByRole('spinbutton', { name: 'Price from' })).toHaveValue(12.5);
  });

  it('reports typing with its field name', async () => {
    const { onChange } = setup();
    await userEvent.type(screen.getByRole('spinbutton', { name: 'Price from' }), '7');
    expect(onChange).toHaveBeenCalledWith('priceMin', '7');
  });
});

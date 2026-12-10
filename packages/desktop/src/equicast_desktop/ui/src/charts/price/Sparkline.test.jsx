import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { Sparkline } from './Sparkline.jsx';

describe('Sparkline', () => {
  it('draws the line from the first value, scaled to the box', () => {
    const { container } = render(<Sparkline values={[1, 3]} label="AAA price" />);
    expect(screen.getByRole('img', { name: 'AAA price' })).toBeInTheDocument();
    const lines = container.querySelectorAll('polyline');
    expect(lines).toHaveLength(2);
    for (const line of lines) expect(line).toHaveAttribute('points', '2.0,22.0 78.0,2.0');
  });

  it('draws a flat line when every value is the same', () => {
    const { container } = render(<Sparkline values={[5, 5, 5]} label="AAA price" />);
    const points = container.querySelector('polyline')?.getAttribute('points');
    expect(points).toBe('2.0,22.0 40.0,22.0 78.0,22.0');
  });

  it.each([[null], [undefined], [[]], [[4]]])('holds the place of %j', (values) => {
    const { container } = render(<Sparkline values={values} label="AAA price" />);
    expect(screen.getByRole('img', { name: 'AAA price not loaded yet' })).toBeInTheDocument();
    expect(container.querySelector('polyline')).not.toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<Sparkline values={[1, 2, 1]} label="AAA price" />);
    expect(await axe(container)).toHaveNoViolations();
  });
});

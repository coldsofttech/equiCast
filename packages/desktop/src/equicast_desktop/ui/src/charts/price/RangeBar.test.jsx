import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import { RangeBar } from './RangeBar.jsx';

const money = (/** @type {number} */ value) => `$${value}`;

describe('RangeBar', () => {
  it('describes the range and the price in its label', () => {
    render(<RangeBar label="52 weeks" low={100} high={200} price={150} format={money} />);
    expect(
      screen.getByRole('img', { name: '52 weeks: low $100, high $200, now $150' }),
    ).toBeInTheDocument();
    expect(screen.getByText('$100')).toBeInTheDocument();
    expect(screen.getByText('$200')).toBeInTheDocument();
  });

  it('says how far the price is from each end', () => {
    render(<RangeBar label="52 weeks" low={100} high={200} price={150} format={money} />);
    expect(screen.getByText('25.0% below high · 50.0% above low')).toBeInTheDocument();
  });

  it('slides the marker to where the price sits', async () => {
    const { container } = render(
      <RangeBar label="1 day" low={100} high={200} price={125} format={money} />,
    );
    await waitFor(() =>
      expect(container.querySelector('.range-marker')).toHaveStyle({ left: '25%' }),
    );
  });

  it('keeps the marker on the track when the price is outside the range', async () => {
    const { container } = render(
      <RangeBar label="1 day" low={100} high={200} price={300} format={money} />,
    );
    await waitFor(() =>
      expect(container.querySelector('.range-marker')).toHaveStyle({ left: '100%' }),
    );
  });

  it('leaves out the price and the hint when there is no price', () => {
    render(<RangeBar label="1 day" low={100} high={200} price={null} format={money} />);
    expect(screen.getByRole('img', { name: '1 day: low $100, high $200' })).toBeInTheDocument();
    expect(screen.queryByText(/below high/)).not.toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <RangeBar label="52 weeks" low={100} high={200} price={150} format={money} />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});

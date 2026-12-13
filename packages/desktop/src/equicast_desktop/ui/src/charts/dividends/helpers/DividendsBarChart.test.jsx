import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DividendsBarChart } from './DividendsBarChart.jsx';

const bars = [
  { key: 'a', axis: 'Jan 24', value: 1, title: 'First', detail: '£1.00' },
  { key: 'b', axis: 'Apr 24', value: 2, title: 'Second', detail: '£2.00' },
];

describe('DividendsBarChart', () => {
  it('is labelled and reads out the latest bar by default', () => {
    render(<DividendsBarChart bars={bars} currency="GBP" label="Dividends per payment, 5Y" />);
    expect(screen.getByRole('img', { name: 'Dividends per payment, 5Y' })).toBeInTheDocument();
    expect(screen.getByText('Second')).toBeInTheDocument();
  });

  it('reads out a bar on hover and returns to the latest on leave', async () => {
    const user = userEvent.setup();
    const { container } = render(<DividendsBarChart bars={bars} currency="GBP" label="Chart" />);
    const rects = container.querySelectorAll('rect.dividends-bar');
    await user.hover(rects[0]);
    expect(screen.getByText('First')).toBeInTheDocument();
    await user.unhover(rects[0]);
    expect(screen.getByRole('img', { name: 'Chart' })).toBeInTheDocument();
    await user.hover(screen.getByRole('img', { name: 'Chart' }));
    await user.unhover(screen.getByRole('img', { name: 'Chart' }));
    expect(screen.getByText('Second')).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<DividendsBarChart bars={bars} currency="GBP" label="Chart" />);
    expect(await axe(container)).toHaveNoViolations();
  });
});

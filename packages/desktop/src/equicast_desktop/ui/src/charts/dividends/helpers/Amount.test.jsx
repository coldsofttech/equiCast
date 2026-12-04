import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render } from '@testing-library/react';
import { Amount } from './Amount.jsx';
import { money, valuation } from './dividends.js';

const usd = { date: '2024-01-01', amount: 1, converted: 0.8, currency: 'USD' };

describe('Amount', () => {
  it('shows the converted amount with the original alongside', () => {
    const worth = valuation([usd], 'GBP');
    const { container } = render(<Amount payment={usd} worth={worth} />);
    expect(container).toHaveTextContent(`${money(0.8, 'GBP')} (${money(1, 'USD')})`);
  });

  it('shows only the amount when there is no conversion', () => {
    const paid = { date: '2024-01-01', amount: 1, currency: 'USD' };
    const { container } = render(<Amount payment={paid} worth={valuation([paid], 'GBP')} />);
    expect(container).toHaveTextContent(money(1, 'USD'));
    expect(container.querySelector('.dividends-original')).toBeNull();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<Amount payment={usd} worth={valuation([usd], 'GBP')} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});

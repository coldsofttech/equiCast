import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { LivePrice } from './LivePrice.jsx';

const quote = {
  price: 91.88,
  change_percent: -0.054,
  currency: 'USD',
  updated: '2026-11-27T15:30:00Z',
};

describe('LivePrice', () => {
  it('shows the price and how far it moved', async () => {
    const { container } = render(<LivePrice quote={quote} />);
    expect(screen.getByRole('status', { name: 'Live price' })).toHaveTextContent('91.88');
    expect(screen.getByText(/5\.40%/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows nothing before a price arrives', () => {
    const { container } = render(<LivePrice quote={null} />);
    expect(container).toBeEmptyDOMElement();
  });
});

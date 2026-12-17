import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { RiskUnrated } from './RiskUnrated.jsx';

describe('RiskUnrated', () => {
  it('lists the holdings left out, with their share and the reason', () => {
    render(
      <RiskUnrated
        rows={[
          { symbol: 'AAPL', name: 'Apple', percent: 12, reason: 'unknown-reason' },
          { symbol: 'X', name: '', percent: null, reason: 'unknown-reason' },
        ]}
      />,
    );
    expect(screen.getByRole('heading', { name: 'Not rated holdings' })).toBeInTheDocument();
    const [first, second] = screen.getAllByRole('listitem');
    expect(first).toHaveTextContent('Apple12% of the value. Could not be measured.');
    expect(second).toHaveTextContent('XCould not be measured.');
  });

  it('shows nothing without rows', () => {
    const { container } = render(<RiskUnrated rows={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});

import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SummaryStrip } from './SummaryStrip.jsx';

describe('SummaryStrip', () => {
  it('shows a loading bar, with the text kept for assistive technology', () => {
    const { container } = render(
      <SummaryStrip
        items={[
          { label: 'Value', value: '£10' },
          { label: 'Profit / loss', value: 'Loading…', loading: true },
        ]}
      />,
    );
    expect(container.querySelector('.skeleton-block')).not.toBeNull();
    expect(screen.getByText('Loading…')).toHaveClass('visually-hidden');
  });

  it('shows the figure when it is not loading', () => {
    const { container } = render(
      <SummaryStrip
        items={[
          { label: 'Value', value: '£10' },
          { label: 'Profit / loss', value: '+£2' },
        ]}
      />,
    );
    expect(container.querySelector('.skeleton-block')).toBeNull();
    expect(screen.getByText('+£2')).toBeInTheDocument();
  });
});

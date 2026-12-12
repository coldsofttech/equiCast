import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ConcentrationSummary } from './ConcentrationSummary.jsx';

const sectors = {
  groups: 4,
  largest: 31.2,
  largest_name: 'Technology',
  coverage: 90,
  label: 'Moderate',
  effective_number: null,
  top3_share: null,
};

describe('ConcentrationSummary', () => {
  it('shows the label, the largest weight and the group count', () => {
    render(<ConcentrationSummary data={{ sector_concentration: sectors }} />);
    expect(screen.getByText('Moderate')).toBeTruthy();
    expect(screen.getByText('Largest: Technology 31%')).toBeTruthy();
    expect(screen.getByText('4 groups')).toBeTruthy();
    expect(screen.queryByText(/Effective number/)).toBeNull();
  });

  it('shows the Pro measures when the API supplies them', () => {
    const pro = { ...sectors, effective_number: 3.456, top3_share: 80 };
    render(<ConcentrationSummary data={{ sector_concentration: pro }} />);
    expect(screen.getByText('Effective number: 3.5')).toBeTruthy();
    expect(screen.getByText('Top 3: 80%')).toBeTruthy();
  });

  it('renders nothing without sector groups', () => {
    const { container } = render(
      <ConcentrationSummary data={{ sector_concentration: { ...sectors, groups: 0 } }} />,
    );
    expect(container.firstChild).toBeNull();
  });
});

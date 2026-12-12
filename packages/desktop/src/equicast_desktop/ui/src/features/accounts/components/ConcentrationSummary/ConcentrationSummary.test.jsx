import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ConcentrationSummary } from './ConcentrationSummary.jsx';

const sectors = {
  groups: 4,
  largest: null,
  largest_name: null,
  coverage: 90,
  label: 'Moderate',
  effective_number: null,
  top3_share: null,
};

const chips = () => screen.getAllByRole('listitem').map((item) => item.textContent);

describe('ConcentrationSummary', () => {
  it('shows the label and the group count without the Pro measures', () => {
    render(<ConcentrationSummary title="Sectors" data={sectors} />);
    expect(screen.getByText('Moderate')).toBeTruthy();
    expect(screen.queryByText(/Largest/)).toBeNull();
    expect(chips()).toEqual(['Groups 4']);
    expect(screen.queryByText(/Effective number/)).toBeNull();
  });

  it('shows the Pro measures, marked as Pro, when the API supplies them', () => {
    const pro = {
      ...sectors,
      largest: 31.2,
      largest_name: 'Technology',
      effective_number: 3.456,
      top3_share: 80,
    };
    render(<ConcentrationSummary title="Sectors" data={pro} />);
    expect(chips()).toEqual([
      ' Pro Largest Technology 31%',
      'Groups 4',
      ' Pro Effective number 3.5',
      ' Pro Top 3 80%',
    ]);
  });

  it('renders nothing without sector groups', () => {
    const { container } = render(
      <ConcentrationSummary title="Sectors" data={{ ...sectors, groups: 0 }} />,
    );
    expect(container.firstChild).toBeNull();
  });
});

import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { LicenseContext } from '../../../../hooks/useLicenseType.js';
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

  it.each([
    ['trial', 3],
    ['pro', 0],
  ])('shows the Pro measures with a %s license, with %i open locks', (type, locks) => {
    const pro = {
      ...sectors,
      largest: 31.2,
      largest_name: 'Technology',
      effective_number: 3.456,
      top3_share: 80,
    };
    render(
      <LicenseContext.Provider value={type}>
        <ConcentrationSummary title="Sectors" data={pro} />
      </LicenseContext.Provider>,
    );
    expect(chips().map((chip) => chip.trim())).toEqual([
      'Largest Technology 31%',
      'Groups 4',
      'Effective number 3.5',
      'Top 3 80%',
    ]);
    expect(screen.queryAllByRole('img')).toHaveLength(locks);
  });

  it('renders nothing without sector groups', () => {
    const { container } = render(
      <ConcentrationSummary title="Sectors" data={{ ...sectors, groups: 0 }} />,
    );
    expect(container.firstChild).toBeNull();
  });
});

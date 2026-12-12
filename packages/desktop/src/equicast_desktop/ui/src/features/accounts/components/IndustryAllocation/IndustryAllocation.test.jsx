import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { IndustryAllocation } from './IndustryAllocation.jsx';

const coverage = { direct: 60, funds: 40, non_equity: 0, unclassified: 0 };
const sector = (name, industry, value) => ({
  name,
  value,
  percent: value,
  industries: [{ name: industry, value, percent: 100, rounded_percent: 100 }],
});
const data = {
  total: 100,
  sectors: [],
  coverage,
  pro_locked: false,
  industries: {
    concentration: { groups: 2, coverage: 60, label: 'Concentrated' },
    sectors: [sector('Technology', 'Software', 45), sector('Energy', 'Oil', 15)],
  },
};

describe('IndustryAllocation', () => {
  it('shows every industry, then those of the chosen sector', () => {
    render(<IndustryAllocation data={data} />);
    expect(screen.getByText(/Covers 60% of your value/)).toBeTruthy();
    expect(screen.getByText('75.0%')).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Sector'), { target: { value: 'Energy' } });
    expect(screen.queryByText('Software')).toBeNull();
    expect(screen.getByText('100.0%')).toBeTruthy();
  });

  it('shows the Pro note when locked', () => {
    render(<IndustryAllocation data={{ ...data, pro_locked: true, industries: null }} />);
    expect(screen.getByText(/Available with Pro/)).toBeTruthy();
    expect(screen.queryByLabelText('Sector')).toBeNull();
  });

  it('is hidden without direct stocks', () => {
    const funds = { ...data, coverage: { ...coverage, direct: 0, funds: 100 } };
    const { container } = render(<IndustryAllocation data={funds} />);
    expect(container.firstChild).toBeNull();
  });
});

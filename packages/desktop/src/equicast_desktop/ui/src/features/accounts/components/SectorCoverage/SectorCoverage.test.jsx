import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { SectorCoverage } from './SectorCoverage.jsx';

const coverage = { direct: 80, funds: 0, non_equity: 20, unclassified: 0 };

describe('SectorCoverage', () => {
  it('lists non-equity buckets and unclassified holdings', () => {
    render(
      <SectorCoverage
        data={{
          total: 100,
          sectors: [],
          buckets: [{ name: 'Cash', value: 0.04, percent: 0.04 }],
          unclassified: [{ symbol: 'XYZ', value: null, reason: 'no_price' }],
          coverage,
        }}
      />,
    );
    expect(screen.getByText('Cash')).toBeTruthy();
    expect(screen.getByText('0.04 · <0.1%')).toBeTruthy();
    expect(screen.getByText('XYZ')).toBeTruthy();
    expect(screen.getByText('No price')).toBeTruthy();
  });

  it('renders nothing when everything is held directly', () => {
    const { container } = render(
      <SectorCoverage data={{ total: 1, sectors: [], coverage: { ...coverage, direct: 100 } }} />,
    );
    expect(container.firstChild).toBeNull();
  });
});

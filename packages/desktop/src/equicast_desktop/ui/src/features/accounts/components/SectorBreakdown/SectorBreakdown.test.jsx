import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { SectorBreakdown } from './SectorBreakdown.jsx';

const data = {
  total: 100,
  sectors: [{ name: 'Technology', value: 100, percent: 100, rounded_percent: 100 }],
  coverage: { direct: 0, funds: 100, non_equity: 0, unclassified: 0 },
  as_of: '2026-09-01',
  stale: true,
  pro_locked: true,
};
const show = (load) => render(<SectorBreakdown load={load} money={String} />);

describe('SectorBreakdown', () => {
  it('shows the free parts and the Pro note when locked', async () => {
    const load = () => Promise.resolve(data);
    show(load);
    expect(await screen.findByText(/100% of your value is classified/)).toBeTruthy();
    expect(screen.getByText(/It may be out of date/)).toBeTruthy();
    expect(screen.getByText(/Available with Pro/)).toBeTruthy();
    expect(screen.queryByRole('button', { name: /Technology/ })).toBeNull();
  });

  it('opens a sector to its holdings with Pro', async () => {
    const contributors = [
      {
        sector: 'Technology',
        contributors: [{ symbol: 'VOO', value: 100, percent: 100, via_fund: true }],
      },
    ];
    const load = () => Promise.resolve({ ...data, pro_locked: false, contributors });
    show(load);
    fireEvent.click(await screen.findByRole('button', { name: /Technology/ }));
    expect(screen.getByText('VOO')).toBeTruthy();
  });

  it('says when it cannot load', async () => {
    const load = () => Promise.reject(new Error('down'));
    show(load);
    expect((await screen.findByRole('alert')).textContent).toMatch(/Could not load/);
  });
});

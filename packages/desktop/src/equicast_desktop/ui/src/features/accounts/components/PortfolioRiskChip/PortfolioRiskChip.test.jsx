import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useRiskChip } from '../../hooks/useRiskChip.jsx';
import { LicenseContext } from '../../../../hooks/useLicenseType.js';

const api = vi.hoisted(() => ({ getAccountRisk: vi.fn(), getPieRisk: vi.fn() }));
vi.mock('../../../../api/accounts/index.js', () => api);

const risk = {
  level: 5,
  name: 'Elevated',
  reason: 'volatility',
  window: { start: '2021-12-06', end: '2026-12-07' },
  total: 1000,
  coverage: 90,
  unrated: [{ symbol: 'NEWCO', name: '', percent: 10, reason: 'limited_history' }],
  pro_locked: false,
  composition: [
    { level: 5, name: 'Elevated', percent: 90 },
    { level: null, name: 'Not rated', percent: 10 },
  ],
  contributors: [{ symbol: 'MSFT', name: 'Microsoft', level: 5, percent: 60, contribution: 70 }],
};

const held = [{ quantity: 1 }];

/** @param {{ pieId?: number, view?: string, rows?: { quantity: number }[] }} props */
function Harness({ pieId, view, rows = held }) {
  return useRiskChip(1, pieId, rows, rows, view);
}

async function openPanel(name = /Elevated/) {
  await userEvent.click(await screen.findByRole('button', { name }));
}

const composition = () => screen.queryByRole('list', { name: 'Value by risk level' });

describe('PortfolioRiskChip', () => {
  beforeEach(() => {
    api.getPieRisk.mockResolvedValue(risk);
    api.getAccountRisk.mockResolvedValue(risk);
  });

  it('shows one level with what drives it and what is not rated', async () => {
    render(<Harness pieId={2} />);
    await openPanel();
    expect(screen.getByText('Microsoft')).toBeInTheDocument();
    expect(screen.getByText('NEWCO')).toBeInTheDocument();
    expect(screen.getByText('Measured from 90% of your value.')).toBeInTheDocument();
    expect(composition()).toBeNull();
    expect(api.getPieRisk).toHaveBeenCalledWith(1, 2);
  });

  it('adds the value by level in the composition view', async () => {
    render(<Harness view="composition" />);
    await openPanel();
    expect(screen.getByText('Microsoft')).toBeInTheDocument();
    expect(composition()).toHaveTextContent('Not rated10%');
    expect(api.getAccountRisk).toHaveBeenCalledWith(1);
  });

  it.each([
    ['trial', 2],
    ['pro', 0],
  ])('marks the Pro parts with a %s license %i times', async (type, marks) => {
    render(
      <LicenseContext.Provider value={type}>
        <Harness view="composition" />
      </LicenseContext.Provider>,
    );
    await openPanel();
    expect(screen.queryAllByText('Pro')).toHaveLength(marks);
  });

  it('says when it is not rated and what Pro would add', async () => {
    api.getAccountRisk.mockResolvedValue({
      ...risk,
      level: null,
      name: 'Not rated',
      coverage: 20,
      pro_locked: true,
      composition: null,
      contributors: null,
    });
    render(<Harness view="composition" />);
    await openPanel(/Not rated/);
    expect(screen.getByText(/Available with Pro/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Manage license' })).toBeNull();
    expect(composition()).toBeNull();
  });

  it('shows and loads nothing when nothing is held', () => {
    api.getAccountRisk.mockClear();
    const { container } = render(<Harness rows={[{ quantity: 0 }]} />);
    expect(container).toBeEmptyDOMElement();
    expect(api.getAccountRisk).not.toHaveBeenCalled();
  });
});

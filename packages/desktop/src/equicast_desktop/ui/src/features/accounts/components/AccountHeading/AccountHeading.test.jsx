import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { AccountHeading } from './AccountHeading.jsx';

vi.mock('../../../../shared/components/GoalStrip/GoalStrip.jsx', () => ({ GoalStrip: () => null }));

const account = {
  name: 'ISA',
  description: '',
  icon: 'bank',
  account_type: 'ISA',
  vendor: '',
};

/** @param {object} summary */
const heading = (summary) => (
  <AccountHeading
    headingRef={{ current: null }}
    account={account}
    summary={summary}
    hidden={false}
    money={(amount) => `£${amount}`}
    importing={false}
    onImport={() => {}}
    onDelete={() => {}}
    onEdit={() => {}}
  />
);

describe('AccountHeading', () => {
  it("shows a skeleton for today's change until the summary arrives", () => {
    render(heading(null));
    expect(screen.getByText("Loading today's change…")).toBeInTheDocument();
  });

  it("shows today's change once the summary has arrived", () => {
    render(heading({ today_change: 12, today_pct: 1.5, updated: new Date() }));
    expect(screen.queryByText("Loading today's change…")).not.toBeInTheDocument();
    expect(screen.getByText('+£12')).toBeInTheDocument();
  });
});

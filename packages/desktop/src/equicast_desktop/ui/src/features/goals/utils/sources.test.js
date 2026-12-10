import { describe, expect, it } from 'vitest';
import { claimedElsewhere, toSelection, toSources } from './sources.js';

const SOURCES = [
  { account_id: 7, pie_id: null, share_type: 'percent', share_value: 60 },
  { account_id: null, pie_id: 3, share_type: 'amount', share_value: 100 },
];

describe('goal sources', () => {
  it('round trips what a goal holds', () => {
    expect(toSources(toSelection(SOURCES))).toEqual([
      { account_id: 7, share_type: 'percent', share_value: 60 },
      { pie_id: 3, share_type: 'amount', share_value: 100 },
    ]);
  });

  it('adds up the shares other active goals claim', () => {
    const goals = [
      { id: 1, status: 'active', sources: SOURCES },
      { id: 2, status: 'archived', sources: SOURCES },
    ];
    expect(claimedElsewhere(goals, 'account:7')).toBe(60);
    expect(claimedElsewhere(goals, 'account:7', 1)).toBe(0);
  });
});

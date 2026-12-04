import { describe, expect, it } from 'vitest';
import {
  eventDetails,
  eventTitle,
  isUpcoming,
  placeEvents,
  splitRatio,
  tone,
} from './keyEvents.js';
import { nearest } from './priceSeries.js';

const DAY = 86_400_000;

describe('tone', () => {
  it('reads earnings by their surprise', () => {
    expect(tone({ type: 'earnings', surprise_pct: 3 })).toBe('up');
    expect(tone({ type: 'earnings', surprise_pct: -3 })).toBe('down');
    expect(tone({ type: 'earnings', surprise_pct: 0 })).toBe('flat');
  });

  it('reads ratings by their action', () => {
    expect(tone({ type: 'rating', action: 'up' })).toBe('up');
    expect(tone({ type: 'rating', action: 'down' })).toBe('down');
    expect(tone({ type: 'rating', action: 'init' })).toBe('flat');
  });

  it('treats a split as neither good nor bad', () => {
    expect(tone({ type: 'split', ratio: 2 })).toBe('flat');
  });
});

describe('isUpcoming', () => {
  it('is an earnings report without a reported figure', () => {
    expect(isUpcoming({ type: 'earnings', reported_eps: null })).toBe(true);
    expect(isUpcoming({ type: 'earnings', reported_eps: 1.2 })).toBe(false);
    expect(isUpcoming({ type: 'split', ratio: 2 })).toBe(false);
  });
});

describe('splitRatio', () => {
  it('says a split the usual way', () => {
    expect(splitRatio(4)).toBe('4-for-1');
    expect(splitRatio(1.5)).toBe('1.5-for-1');
    expect(splitRatio(0.5)).toBe('1-for-2');
  });
});

describe('eventTitle', () => {
  it('titles earnings', () => {
    expect(eventTitle({ type: 'earnings', reported_eps: null })).toBe('Earnings expected');
    expect(eventTitle({ type: 'earnings', reported_eps: 1, surprise_pct: 2 })).toBe(
      'Earnings beat',
    );
    expect(eventTitle({ type: 'earnings', reported_eps: 1, surprise_pct: -2 })).toBe(
      'Earnings miss',
    );
    expect(eventTitle({ type: 'earnings', reported_eps: 1, surprise_pct: 0 })).toBe('Earnings');
  });

  it('titles ratings with the firm', () => {
    expect(eventTitle({ type: 'rating', action: 'up', firm: 'Acme' })).toBe('Upgrade · Acme');
    expect(eventTitle({ type: 'rating', action: 'down', firm: 'Acme' })).toBe('Downgrade · Acme');
    expect(eventTitle({ type: 'rating', action: '?', firm: 'Acme' })).toBe('Rating · Acme');
  });

  it('titles a split', () => {
    expect(eventTitle({ type: 'split', ratio: 4 })).toBe('Stock split 4-for-1');
  });
});

describe('eventDetails', () => {
  it('lists the earnings figures that are known', () => {
    const rows = eventDetails({
      type: 'earnings',
      eps_estimate: 1.5,
      reported_eps: 1.6,
      surprise_pct: 6.29,
    });
    expect(rows).toEqual([
      ['EPS estimate', '1.50'],
      ['EPS actual', '1.60'],
      ['Surprise', '+6.29%'],
    ]);
  });

  it('leaves out what is unknown', () => {
    expect(eventDetails({ type: 'earnings', eps_estimate: 1 })).toEqual([['EPS estimate', '1.00']]);
  });

  it('lists a rating change and its price target', () => {
    const rows = eventDetails({
      type: 'rating',
      from_grade: 'Hold',
      to_grade: 'Buy',
      prior_price_target: 100,
      current_price_target: 120,
    });
    expect(rows).toEqual([
      ['Rating', 'Hold → Buy'],
      ['Price target', '100.00 → 120.00'],
    ]);
  });

  it('has no details for a split', () => {
    expect(eventDetails({ type: 'split', ratio: 2 })).toEqual([]);
  });
});

describe('placeEvents', () => {
  const t0 = Date.parse('2024-01-01');
  const bars = [0, 1, 2].map((offset) => ({ time: t0 + offset * DAY }));
  /** @param {number} time */
  const xOf = (time) => ((time - t0) / DAY) * 50;
  /** @param {import('./keyEvents.js').KeyEvent[]} events */
  const place = (events) => placeEvents(events, bars, xOf, 500, nearest);

  it('places nothing without bars', () => {
    expect(placeEvents([{ type: 'split', date: '2024-01-02' }], [], xOf, 500, nearest)).toEqual(
      [],
    );
  });

  it('sits an event at the bar nearest its date', () => {
    const event = { type: 'split', date: '2024-01-02', ratio: 2 };
    expect(place([event])).toEqual([{ x: 50, events: [event], id: '0-2024-01-02' }]);
  });

  it('merges events that fall on the same spot into one marker', () => {
    const events = [
      { type: 'split', date: '2024-01-02', ratio: 2 },
      { type: 'rating', date: '2024-01-02', action: 'up' },
    ];
    const [marker, ...rest] = place(events);
    expect(rest).toEqual([]);
    expect(marker.events).toEqual(events);
    expect(marker.x).toBe(50);
  });

  it('drops an event outside the chart', () => {
    expect(place([{ type: 'earnings', date: '2024-01-10', reported_eps: 1 }])).toEqual([]);
  });

  it('pins the next earnings report to the right edge', () => {
    const next = { type: 'earnings', date: '2024-02-01', reported_eps: null };
    const markers = place([next]);
    expect(markers).toHaveLength(1);
    expect(markers[0].x).toBe(500);
    expect(markers[0].events).toEqual([next]);
  });
});

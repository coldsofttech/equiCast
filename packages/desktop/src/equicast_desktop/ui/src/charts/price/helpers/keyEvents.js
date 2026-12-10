import config from '../../../config/config.json';

const DAY_MS = config.charts.price.dayMs;

/** Markers closer than this many pixels merge into one numbered marker. */
const MERGE_GAP = config.charts.price.mergeGap;

export const EVENT_KINDS = config.charts.price.eventKinds;

/**
 * One earnings report, analyst rating or split; the fields present depend on `type`.
 *
 * @typedef {object} EventFields
 * @property {string} type
 * @property {number | null} [surprise_pct]
 * @property {number | null} [eps_estimate]
 * @property {number | null} [reported_eps]
 * @property {string | null} [action]
 * @property {string | null} [firm]
 * @property {string | null} [from_grade]
 * @property {string | null} [to_grade]
 * @property {number | null} [current_price_target]
 * @property {number | null} [prior_price_target]
 * @property {number} [ratio]
 */

/** An event with the date it happened on, as the API returns it. @typedef {EventFields & { date: string }} KeyEvent */

/** @typedef {{ x: number, events: KeyEvent[] }} Marker */
/** @typedef {Marker & { id: string }} PlacedMarker */

/**
 * @param {number} value
 * @param {number} [digits]
 */
const number = (value, digits = 2) =>
  value.toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });

/**
 * `up`, `down` or `flat`: whether the event was good news, bad news or neither.
 *
 * @param {EventFields} event
 */
export function tone(event) {
  if (event.type === 'earnings') {
    if ((event.surprise_pct ?? 0) > 0) return 'up';
    if ((event.surprise_pct ?? 0) < 0) return 'down';
  }
  if (event.type === 'rating') {
    if (event.action === 'up') return 'up';
    if (event.action === 'down') return 'down';
  }
  return 'flat';
}

/**
 * An earnings report the company has yet to make.
 *
 * @param {EventFields} event
 */
export const isUpcoming = (event) => event.type === 'earnings' && event.reported_eps == null;

/**
 * A split as it is normally said: 4-for-1, or 1-for-2 for a reverse split.
 *
 * @param {number} ratio
 */
export function splitRatio(ratio) {
  /** @param {number} value */
  const text = (value) => Number(value.toFixed(4)).toString();
  return ratio >= 1 ? `${text(ratio)}-for-1` : `1-for-${text(1 / ratio)}`;
}

/**
 * The headline of one event, e.g. "Earnings beat by 6.29%".
 *
 * @param {EventFields} event
 */
export function eventTitle(event) {
  if (event.type === 'earnings') {
    if (isUpcoming(event)) return 'Earnings expected';
    if ((event.surprise_pct ?? 0) > 0) return 'Earnings beat';
    if ((event.surprise_pct ?? 0) < 0) return 'Earnings miss';
    return 'Earnings';
  }
  if (event.type === 'rating') {
    /** @type {Record<string, string>} */
    const verbs = { up: 'Upgrade', down: 'Downgrade', init: 'Initiated', reit: 'Reiterated' };
    const verb = verbs[event.action ?? ''];
    return `${verb ?? 'Rating'} · ${event.firm}`;
  }
  return `Stock split ${splitRatio(event.ratio ?? 1)}`;
}

/**
 * The detail lines of one event as `[label, value]` pairs, leaving out what is unknown.
 *
 * @param {EventFields} event
 */
export function eventDetails(event) {
  /** @type {[string, string][]} */
  const rows = [];
  if (event.type === 'earnings') {
    if (event.eps_estimate != null) rows.push(['EPS estimate', number(event.eps_estimate)]);
    if (event.reported_eps != null) rows.push(['EPS actual', number(event.reported_eps)]);
    if (event.surprise_pct != null) {
      const sign = event.surprise_pct > 0 ? '+' : '';
      rows.push(['Surprise', `${sign}${number(event.surprise_pct)}%`]);
    }
  } else if (event.type === 'rating') {
    if (event.from_grade || event.to_grade) {
      rows.push([
        'Rating',
        event.from_grade
          ? `${event.from_grade} → ${event.to_grade || '—'}`
          : (event.to_grade ?? ''),
      ]);
    }
    if (event.current_price_target != null) {
      const prior =
        event.prior_price_target != null ? `${number(event.prior_price_target)} → ` : '';
      rows.push(['Price target', `${prior}${number(event.current_price_target)}`]);
    }
  }
  return rows;
}

/**
 * Places events on the chart. Each event sits at the visible bar nearest its date; events whose
 * markers would overlap merge into one numbered marker. The next earnings report, if it falls
 * after the last bar, is pinned to the right edge.
 *
 * @param {KeyEvent[]} events The events to place, oldest first.
 * @param {{time: number}[]} bars The visible bars, oldest first.
 * @param {(time: number) => number} xOf Where a bar's time falls on the chart, in pixels.
 * @param {number} edge Where the right edge of the plot falls, in pixels.
 * @param {(bars: {time: number}[], time: number) => number} nearest Index of the bar nearest a time.
 */
export function placeEvents(events, bars, xOf, edge, nearest) {
  if (bars.length === 0) return [];
  const first = bars[0].time - DAY_MS;
  const last = bars[bars.length - 1].time + DAY_MS;
  /** @type {Marker[]} */
  const placed = [];
  /** @type {Marker | null} */
  let upcoming = null;
  for (const event of events) {
    const time = Date.parse(event.date);
    if (time >= first && time <= last) {
      placed.push({ x: xOf(bars[nearest(bars, time)].time), events: [event] });
    } else if (time > last && isUpcoming(event) && !upcoming) {
      upcoming = { x: edge, events: [event] };
    }
  }
  placed.sort((a, b) => a.x - b.x);
  /** @type {Marker[]} */
  const markers = [];
  for (const item of placed) {
    const previous = markers[markers.length - 1];
    if (previous && item.x - previous.x < MERGE_GAP) {
      previous.events.push(...item.events);
      previous.x =
        (previous.x * (previous.events.length - item.events.length) + item.x) /
        previous.events.length;
    } else {
      markers.push(item);
    }
  }
  if (upcoming) markers.push(upcoming);
  return markers.map((marker, index) => ({ ...marker, id: `${index}-${marker.events[0].date}` }));
}

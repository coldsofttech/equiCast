/** Turns the history API's parallel lists into one object per trading day. */
export function toBars(history) {
  return history.dates.map((date, i) => ({
    date,
    time: Date.parse(date),
    open: history.open[i],
    high: history.high[i],
    low: history.low[i],
    close: history.close[i],
  }));
}

const iso = (date) => date.toISOString().slice(0, 10);

function monthsBack(last, months) {
  const day = new Date(`${last}T00:00:00Z`);
  day.setUTCMonth(day.getUTCMonth() - months);
  return iso(day);
}

function daysBack(last, days) {
  const day = new Date(`${last}T00:00:00Z`);
  day.setUTCDate(day.getUTCDate() - days);
  return iso(day);
}

/** Every period the chart can offer, with the date it starts from given the latest trading day. */
const PERIODS = [
  { key: '1W', from: (last) => daysBack(last, 7) },
  { key: '1M', from: (last) => monthsBack(last, 1) },
  { key: '6M', from: (last) => monthsBack(last, 6) },
  { key: 'YTD', from: (last) => `${last.slice(0, 4)}-01-01` },
  { key: '1Y', from: (last) => monthsBack(last, 12) },
  { key: '2Y', from: (last) => monthsBack(last, 24) },
  { key: '3Y', from: (last) => monthsBack(last, 36) },
  { key: '5Y', from: (last) => monthsBack(last, 60) },
  { key: '10Y', from: (last) => monthsBack(last, 120) },
];

/**
 * The periods the history actually covers, shortest first, ending with MAX. A period is offered
 * only when the first trading day is on or before its start, so a young listing shows fewer.
 */
export function availablePeriods(bars) {
  if (bars.length === 0) return [];
  const first = bars[0].date;
  const last = bars[bars.length - 1].date;
  const covered = PERIODS.filter((period) => first <= period.from(last)).map((period) => period.key);
  return [...covered, 'MAX'];
}

/** The bars inside a period (all of them for MAX). */
export function sliceBars(bars, period) {
  if (period === 'MAX' || bars.length === 0) return bars;
  const found = PERIODS.find((item) => item.key === period);
  if (!found) return bars;
  const start = found.from(bars[bars.length - 1].date);
  const index = bars.findIndex((bar) => bar.date >= start);
  return index === -1 ? bars : bars.slice(index);
}

/** Merges runs of consecutive bars so at most `max` remain, keeping each run's true open/high/low/close. */
export function aggregate(bars, max) {
  if (bars.length <= max) return bars;
  const size = Math.ceil(bars.length / max);
  const out = [];
  for (let i = 0; i < bars.length; i += size) {
    const run = bars.slice(i, i + size);
    const end = run[run.length - 1];
    out.push({
      date: end.date,
      time: end.time,
      open: run[0].open,
      high: Math.max(...run.map((bar) => bar.high)),
      low: Math.min(...run.map((bar) => bar.low)),
      close: end.close,
    });
  }
  return out;
}

/** The index of the bar nearest in time to `time`. */
export function nearest(bars, time) {
  let best = 0;
  for (let i = 1; i < bars.length; i += 1) {
    if (Math.abs(bars[i].time - time) < Math.abs(bars[best].time - time)) best = i;
  }
  return best;
}

/** Axis label for a date, getting coarser as the span grows. */
export function dateLabel(time, spanDays) {
  const date = new Date(time);
  if (spanDays > 365 * 2) return String(date.getUTCFullYear());
  const options =
    spanDays > 90
      ? { month: 'short', year: '2-digit', timeZone: 'UTC' }
      : { day: 'numeric', month: 'short', timeZone: 'UTC' };
  return new Intl.DateTimeFormat(undefined, options).format(date);
}

import { useMemo, useState } from 'react';
import config from '../../../config/config.json';
import { Amount } from './Amount.jsx';
import { DividendsBarChart } from './DividendsBarChart.jsx';
import {
  defaultPeriod,
  longDate,
  money,
  periodsFor,
  shortDate,
  today,
  totalsByYear,
  valuation,
  withinPeriod,
} from './dividends.js';

const MODES = config.charts.dividends.modes;
/** @typedef {import('./dividends.js').Payment} Payment */
/** @typedef {Payment & { sortValue: number }} Row */

/** @type {Record<string, (a: Row, b: Row) => number>} */
const SORTS = {
  'Newest first': (a, b) => b.date.localeCompare(a.date),
  'Oldest first': (a, b) => a.date.localeCompare(b.date),
  'Highest amount': (a, b) => b.sortValue - a.sortValue,
  'Lowest amount': (a, b) => a.sortValue - b.sortValue,
};

/** Every payment as bars, per payment or per year, over the same periods as the price chart. */
export function AllDividends(
  /** @type {{ payments: Payment[], currency: string }} */ { payments, currency },
) {
  const worth = useMemo(() => valuation(payments, currency), [payments, currency]);
  const periods = useMemo(() => periodsFor(payments, today()), [payments]);
  const [period, setPeriod] = useState(() => defaultPeriod(periods));
  const [mode, setMode] = useState(MODES[0]);
  const [year, setYear] = useState('');
  const [sort, setSort] = useState('Newest first');
  const inPeriod = useMemo(() => withinPeriod(payments, period, today()), [payments, period]);
  const years = useMemo(
    () => [...new Set(inPeriod.map((payment) => payment.date.slice(0, 4)))].reverse(),
    [inPeriod],
  );
  // A year picked under a longer period may not exist in a shorter one.
  const chosenYear = years.includes(year) ? year : '';
  const shown = useMemo(
    () =>
      chosenYear ? inPeriod.filter((payment) => payment.date.startsWith(chosenYear)) : inPeriod,
    [inPeriod, chosenYear],
  );
  const total = shown.reduce((sum, payment) => sum + worth.value(payment), 0);
  const rows = shown
    .map((payment) => ({ ...payment, sortValue: worth.value(payment) }))
    // eslint-disable-next-line security/detect-object-injection -- `sort` is one of the SORTS keys
    .sort(SORTS[sort]);

  const bars =
    mode === 'Per year'
      ? totalsByYear(shown, worth.value).map(({ year, total }) => ({
          key: year,
          axis: year,
          value: total,
          title: year,
          detail: money(total, worth.currency),
        }))
      : shown.map((payment) => ({
          key: payment.date,
          axis: shortDate(payment.date),
          value: worth.value(payment),
          title: longDate(payment.date),
          detail: money(worth.value(payment), worth.currency),
        }));

  return (
    <div className="dividends-all">
      <div className="chart-modes" role="group" aria-label="Dividend chart">
        {MODES.map((name) => (
          <button
            key={name}
            type="button"
            aria-pressed={mode === name}
            onClick={() => setMode(name)}
          >
            {name}
          </button>
        ))}
      </div>
      <div className="chart-periods" role="group" aria-label="Time period">
        {periods.map((key) => (
          <button
            key={key}
            type="button"
            aria-pressed={period === key}
            onClick={() => setPeriod(key)}
          >
            {key}
          </button>
        ))}
      </div>
      <div className="dividends-filters">
        {years.length > 1 && (
          <div className="dividends-filter">
            <span id="dividends-year-label" className="dividends-filter-label">
              Year
            </span>
            <div className="dividends-chips" role="group" aria-labelledby="dividends-year-label">
              <button type="button" aria-pressed={!chosenYear} onClick={() => setYear('')}>
                All
              </button>
              {years.map((name) => (
                <button
                  key={name}
                  type="button"
                  aria-pressed={chosenYear === name}
                  onClick={() => setYear(chosenYear === name ? '' : name)}
                >
                  {name}
                </button>
              ))}
            </div>
          </div>
        )}
        <div className="dividends-filter">
          <span id="dividends-sort-label" className="dividends-filter-label">
            Sort table
          </span>
          <div className="dividends-chips" role="group" aria-labelledby="dividends-sort-label">
            {Object.keys(SORTS).map((name) => (
              <button
                key={name}
                type="button"
                aria-pressed={sort === name}
                onClick={() => setSort(name)}
              >
                {name}
              </button>
            ))}
          </div>
        </div>
      </div>
      <p className="dividends-summary">
        {shown.length} {shown.length === 1 ? 'payment' : 'payments'} ·{' '}
        {money(total, worth.currency)} in total
      </p>
      {bars.length > 0 ? (
        <DividendsBarChart
          bars={bars}
          currency={worth.currency}
          label={`Dividends ${mode.toLowerCase()}, ${period}`}
        />
      ) : (
        <p className="muted">No dividends in this period.</p>
      )}
      <table className="dividends-table">
        <caption className="visually-hidden">Dividends paid, sorted: {sort.toLowerCase()}</caption>
        <thead>
          <tr>
            <th scope="col">Ex-dividend date</th>
            <th scope="col">Amount</th>
            <th scope="col">Rate on the day</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((payment) => (
            <tr key={payment.date}>
              <th scope="row">{longDate(payment.date)}</th>
              <td>
                <Amount payment={payment} worth={worth} />
              </td>
              <td>
                {payment.rate != null && payment.currency !== currency
                  ? payment.rate.toFixed(4)
                  : '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

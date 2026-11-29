import './DividendsCard.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import { getDividends } from '../../api/api.js';
import { Drawer } from '../../components/Drawer/Drawer.jsx';
import {
  defaultPeriod,
  niceScale,
  periodsFor,
  totalsByYear,
  valuation,
  withinPeriod,
} from './dividends.js';

const TILE_MIN = 200;
const TILE_GAP = 16;
const MIN_TILES = 3;
const MODES = ['Per payment', 'Per year'];
const SORTS = {
  'Newest first': (a, b) => b.date.localeCompare(a.date),
  'Oldest first': (a, b) => a.date.localeCompare(b.date),
  'Highest amount': (a, b) => b.sortValue - a.sortValue,
  'Lowest amount': (a, b) => a.sortValue - b.sortValue,
};

const WIDTH = 720;
const HEIGHT = 280;
const MARGIN = { top: 12, right: 12, bottom: 28, left: 64 };

const today = () => new Date().toISOString().slice(0, 10);

function money(value, currency) {
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency,
      currencyDisplay: 'narrowSymbol',
      minimumFractionDigits: 2,
      // Split-adjusted payments can be a fraction of a cent, so more than two digits are kept.
      maximumFractionDigits: 4,
    }).format(value);
  } catch {
    return value.toFixed(2);
  }
}

const longDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });

const shortDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { month: 'short', year: '2-digit' });

/** An amount in the shown currency, followed by what it was in the security's own when different. */
function Amount({ payment, worth }) {
  const original = worth.original(payment);
  return (
    <>
      {money(worth.value(payment), worth.currency)}
      {original && (
        <span className="dividends-original"> ({money(original.amount, original.currency)})</span>
      )}
    </>
  );
}

/** Bars over a y-axis from zero; hovering or focusing one reads it out below the chart. */
function BarChart({ bars, currency, label }) {
  const [active, setActive] = useState(null);
  const innerWidth = WIDTH - MARGIN.left - MARGIN.right;
  const innerHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const { step, top } = niceScale(Math.max(...bars.map((bar) => bar.value), 0));
  const band = innerWidth / bars.length;
  const width = Math.max(Math.min(band * 0.7, 48), 2);
  const every = Math.ceil(bars.length / 8);
  const y = (value) => MARGIN.top + innerHeight - (value / top) * innerHeight;
  const shown = bars[active ?? bars.length - 1];

  return (
    <figure className="dividends-chart">
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={label}
        onMouseLeave={() => setActive(null)}
      >
        {[0, 1, 2, 3, 4].map((tick) => (
          <g key={tick}>
            <line
              className="dividends-grid"
              x1={MARGIN.left}
              x2={WIDTH - MARGIN.right}
              y1={y(tick * step)}
              y2={y(tick * step)}
            />
            <text className="dividends-tick" x={MARGIN.left - 8} y={y(tick * step) + 4} textAnchor="end">
              {money(tick * step, currency)}
            </text>
          </g>
        ))}
        {bars.map((bar, index) => {
          const x = MARGIN.left + band * index + (band - width) / 2;
          return (
            <g key={bar.key}>
              <rect
                className="dividends-bar"
                data-active={index === (active ?? bars.length - 1)}
                x={x}
                y={y(bar.value)}
                width={width}
                height={MARGIN.top + innerHeight - y(bar.value)}
                rx={Math.min(width / 4, 4)}
                onMouseEnter={() => setActive(index)}
              />
              {index % every === 0 && (
                <text
                  className="dividends-tick"
                  x={x + width / 2}
                  y={HEIGHT - 8}
                  textAnchor="middle"
                >
                  {bar.axis}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      <figcaption className="dividends-readout" aria-live="polite">
        <strong>{shown.title}</strong> {shown.detail}
      </figcaption>
    </figure>
  );
}

/** Every payment as bars, per payment or per year, over the same periods as the price chart. */
function AllDividends({ payments, currency }) {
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
    () => (chosenYear ? inPeriod.filter((payment) => payment.date.startsWith(chosenYear)) : inPeriod),
    [inPeriod, chosenYear],
  );
  const total = shown.reduce((sum, payment) => sum + worth.value(payment), 0);
  const rows = shown
    .map((payment) => ({ ...payment, sortValue: worth.value(payment) }))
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
          <button key={name} type="button" aria-pressed={mode === name} onClick={() => setMode(name)}>
            {name}
          </button>
        ))}
      </div>
      <div className="chart-periods" role="group" aria-label="Time period">
        {periods.map((key) => (
          <button key={key} type="button" aria-pressed={period === key} onClick={() => setPeriod(key)}>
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
              <button key={name} type="button" aria-pressed={sort === name} onClick={() => setSort(name)}>
                {name}
              </button>
            ))}
          </div>
        </div>
      </div>
      <p className="dividends-summary">
        {shown.length} {shown.length === 1 ? 'payment' : 'payments'} · {money(total, worth.currency)}{' '}
        in total
      </p>
      {bars.length > 0 ? (
        <BarChart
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
              <td>{payment.rate != null && payment.currency !== currency ? payment.rate.toFixed(4) : '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * The latest dividends as cards, as many as fit the width (never fewer than three), and See all
 * for the whole record. Each payment is valued at the exchange rate of its own day. Loads on its
 * own, and is left out altogether for an instrument that has paid nothing.
 */
export function DividendsCard({ symbol, currency = 'GBP' }) {
  const [payments, setPayments] = useState(null);
  const [error, setError] = useState('');
  const [open, setOpen] = useState(false);
  const [tiles, setTiles] = useState(MIN_TILES);
  const bodyRef = useRef(null);

  useEffect(() => {
    let current = true;
    setPayments(null);
    setError('');
    getDividends(symbol, currency)
      .then((body) => {
        if (current) setPayments(body.payments);
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [symbol, currency]);

  const hasPayments = payments?.length > 0;

  // Only while the card is on screen: it renders nothing until there is something to show.
  useEffect(() => {
    const body = bodyRef.current;
    if (!body || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(([entry]) => {
      const width = entry.contentRect.width;
      setTiles(Math.max(MIN_TILES, Math.floor((width + TILE_GAP) / (TILE_MIN + TILE_GAP))));
    });
    observer.observe(body);
    return () => observer.disconnect();
  }, [hasPayments]);

  const worth = useMemo(() => valuation(payments ?? [], currency), [payments, currency]);

  if (!error && !hasPayments) return null;

  return (
    <>
      <section className="dividends-card" aria-labelledby="dividends-title">
        <div className="stats-head">
          <h2 id="dividends-title" className="cagr-title">
            Dividends
          </h2>
          {hasPayments && payments.length > tiles && (
            <button type="button" className="link-button stats-toggle" onClick={() => setOpen(true)}>
              See all ({payments.length})
            </button>
          )}
        </div>
        {error && (
          <p className="login-error" role="alert">
            {error}
          </p>
        )}
        {hasPayments && (
          <div ref={bodyRef} className="dividends-body" style={{ '--tiles': tiles }}>
            <ul className="dividends-grid-tiles">
              {[...payments]
                .reverse()
                .slice(0, tiles)
                .map((payment) => (
                  <li key={payment.date} className="dividends-tile">
                    <span className="dividends-amount">
                      <Amount payment={payment} worth={worth} />
                    </span>
                    <span className="dividends-label">Ex-dividend date</span>
                    <time dateTime={payment.date} className="dividends-date">
                      {longDate(payment.date)}
                    </time>
                  </li>
                ))}
            </ul>
          </div>
        )}
      </section>
      {/* Outside the card, like the news drawer: its entrance animation would anchor the drawer. */}
      <Drawer open={open} title="Dividends" onClose={() => setOpen(false)}>
        {hasPayments && <AllDividends payments={payments} currency={currency} />}
      </Drawer>
    </>
  );
}

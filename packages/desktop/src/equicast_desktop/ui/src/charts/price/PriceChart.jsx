import './PriceChart.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import { BsCalendar2Event, BsSearch, BsX } from 'react-icons/bs';
import { getEvents, getHistory, getIntraday, searchMarket } from '../../api/api.js';
import { InstrumentLabel } from '../../components/InstrumentLabel/InstrumentLabel.jsx';
import { comparable, normalise } from './compareTypes.js';
import { EventFilters, EventMarkers, EventPopover } from './KeyEvents.jsx';
import { EVENT_KINDS, placeEvents } from './keyEvents.js';
import {
  aggregate,
  availablePeriods,
  dateLabel,
  nearest,
  sliceBars,
  sliceHourly,
  stampLabel,
  toBars,
  toIntradayBars,
  intradayInterval,
} from './priceSeries.js';

const DEFAULT_WIDTH = 900;
const MARGIN = { top: 12, right: 16, bottom: 28, left: 60 };
const TICKS = 5;
const MAX_POINTS = 360;
const MAX_CANDLES = 90;
const MODES = ['Line', 'Area', 'Candles'];
const DAY_MS = 86_400_000;
// Room under the axis for the key-event markers.
const STRIP_HEIGHT = 34;

const price = (value) =>
  value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const change = (value) => `${value >= 0 ? '▲' : '▼'} ${Math.abs(value * 100).toFixed(1)}%`;

/** Loads one instrument's daily history; `symbol` may be empty to load nothing. */
function useHistory(symbol) {
  const [state, setState] = useState({ bars: null, error: '' });

  useEffect(() => {
    setState({ bars: null, error: '' });
    if (!symbol) return undefined;
    let current = true;
    getHistory(symbol)
      .then((body) => {
        if (current) setState({ bars: toBars(body), error: '' });
      })
      .catch((err) => {
        if (current) setState({ bars: null, error: err.message });
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  return state;
}

/**
 * Loads an instrument's key events, so the chart knows whether there is anything to offer.
 */
function useEvents(symbol, enabled) {
  const [state, setState] = useState({ symbol: '', events: null, error: '' });

  useEffect(() => {
    if (!enabled || !symbol || state.symbol === symbol) return undefined;
    let current = true;
    getEvents(symbol)
      .then((body) => {
        if (current) setState({ symbol, events: body.events, error: '' });
      })
      .catch((err) => {
        if (current) setState({ symbol, events: [], error: err.message });
      });
    return () => {
      current = false;
    };
  }, [enabled, symbol, state.symbol]);

  return enabled && state.symbol === symbol ? state : { events: null, error: '' };
}

/**
 * Loads the `interval` bars (5m or 1h), and the latest session's hours, while one is set, and again every `minutes` minutes
 * so the chart stays live without the user doing anything.
 */
function useIntraday(symbol, interval, minutes) {
  const [series, setSeries] = useState(null);

  useEffect(() => {
    setSeries(null);
    if (!symbol || !interval) return undefined;
    let current = true;
    const load = () =>
      getIntraday(symbol, interval)
        .then((body) => {
          if (current) {
            setSeries({
              bars: toIntradayBars(body),
              session: body.session_start
                ? { start: Date.parse(body.session_start), end: Date.parse(body.session_end) }
                : null,
            });
          }
        })
        .catch(() => {});
    load();
    const timer = setInterval(load, minutes * 60_000);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [symbol, interval, minutes]);

  return series;
}

/** A search box that picks a second instrument to compare against. */
function CompareSearch({ instrumentType, onPick }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');

  async function search(event) {
    event.preventDefault();
    const text = query.trim();
    if (!text) return;
    setError('');
    try {
      setResults(comparable(instrumentType, await searchMarket(text)));
    } catch (err) {
      setResults(null);
      setError(err.message);
    }
  }

  /** Moves focus through the input and the result buttons with the arrow keys. */
  function navigate(event) {
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
    const stops = [
      event.currentTarget.querySelector('input'),
      ...event.currentTarget.querySelectorAll('.chart-compare-menu button:not(:disabled)'),
    ];
    const index = stops.indexOf(document.activeElement);
    if (index < 0) return;
    event.preventDefault();
    const step = event.key === 'ArrowDown' ? 1 : -1;
    stops[Math.min(Math.max(index + step, 0), stops.length - 1)].focus();
  }

  return (
    <form className="chart-compare" onSubmit={search} onKeyDown={navigate}>
      <label className="chart-compare-field">
        <BsSearch aria-hidden="true" />
        <span className="visually-hidden">Compare against a stock or ETF</span>
        <input
          type="search"
          placeholder="Compare against a stock, ETF…"
          autoComplete="off"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>
      {error && (
        <p className="login-error chart-compare-menu" role="alert">
          {error}
        </p>
      )}
      {results && (
        <ul className="chart-compare-menu" aria-label="Comparison results">
          {results.length === 0 && <li className="muted">No matches found.</li>}
          {results.map((item) => (
            <li key={`${item.symbol}-${item.exchange}`}>
              <button
                type="button"
                onClick={() => {
                  onPick(item);
                  setResults(null);
                  setQuery('');
                }}
              >
                <InstrumentLabel instrument={item} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </form>
  );
}

/**
 * Price history for one instrument as a line, area or candle chart. The period buttons only
 * offer ranges the history covers. Comparing against a second instrument switches to percentage
 * change from the start of the period.
 */
export function PriceChart({
  symbol,
  name = '',
  instrumentType = '',
  livePrice = null,
  refreshMinutes = 5,
  defaultPeriod = 'MAX',
}) {
  const { bars, error } = useHistory(symbol);
  const [mode, setMode] = useState('Line');
  const [period, setPeriod] = useState(defaultPeriod);
  const [compare, setCompare] = useState(null);
  const { bars: compareBars, error: compareError } = useHistory(compare?.symbol);
  const [hover, setHover] = useState(null);
  const [showEvents, setShowEvents] = useState(false);
  const [kinds, setKinds] = useState(() => new Set(EVENT_KINDS.map((kind) => kind.type)));
  const [openId, setOpenId] = useState(null);
  const { events, error: eventsError } = useEvents(
    symbol,
    // An index, a future, a currency or a coin has no splits, dividends, earnings or analyst actions to mark.
    !['index', 'future', 'currency', 'cryptocurrency'].includes(normalise(instrumentType)),
  );
  // The switch only appears for an instrument that has events to show.
  const eventsOn = showEvents && events?.length > 0;
  const svgRef = useRef(null);
  // Drawn at its real pixel width so text and strokes keep their size on wide screens.
  const [width, setWidth] = useState(DEFAULT_WIDTH);
  const plotHeight = Math.round(Math.min(Math.max(width * 0.3, 240), 380));
  const height = plotHeight + (eventsOn ? STRIP_HEIGHT : 0);

  const interval = bars ? intradayInterval(period, bars) : period === '1D' ? '5m' : null;
  const hourlyPeriod = interval !== null;
  const intraday = useIntraday(symbol, interval, refreshMinutes);
  const periods = useMemo(() => (bars ? ['1D', ...availablePeriods(bars)] : []), [bars]);
  useEffect(() => {
    if (periods.length > 0 && !periods.includes(period)) setPeriod('MAX');
  }, [periods, period]);
  useEffect(() => {
    setCompare(null);
    setHover(null);
  }, [symbol]);
  useEffect(() => {
    setOpenId(null);
  }, [symbol, period, eventsOn, kinds, mode, compare]);

  // Hourly views have no matching comparison data, so the search is offered on daily periods only.
  const comparing = Boolean(compare && compareBars && !hourlyPeriod);
  const candles = mode === 'Candles' && !comparing;
  // The day view is the last 24 hours up to now, fixed whenever new data or a new price arrives.
  const dayNow = useMemo(() => Date.now(), [intraday, livePrice, period]); // eslint-disable-line react-hooks/exhaustive-deps
  // Candles show the latest session instead, since a weekend leaves this window empty.
  const dayView = period === '1D' && hourlyPeriod && intraday?.bars.length > 0 && !candles;
  const visible = useMemo(() => {
    if (!bars) return [];
    if (dayView) {
      const from = dayNow - DAY_MS;
      const all = intraday.bars;
      const inDay = all.filter((bar) => bar.time >= from);
      const price = livePrice ?? all[all.length - 1].close;
      const flat = (time, close) => ({
        date: stampLabel(time),
        time,
        open: close,
        high: close,
        low: close,
        close,
      });
      // Where the vendor has no bars (overnight, weekends, or since the last bar) the line stays
      // flat at the last known price instead of leaving the chart blank.
      const before = all.filter((bar) => bar.time < from).pop();
      const start = flat(from, before?.close ?? inDay[0]?.close ?? price);
      return aggregate([start, ...inDay, flat(dayNow, price)], MAX_POINTS);
    }
    // Until the hourly bars arrive, show the daily ones so the chart never blanks.
    const slice =
      hourlyPeriod && intraday?.bars.length > 0
        ? sliceHourly(intraday.bars, period)
        : sliceBars(bars, period === '1D' ? '1W' : period);
    return aggregate(slice, candles ? MAX_CANDLES : MAX_POINTS);
  }, [bars, period, candles, intraday, hourlyPeriod, livePrice, dayView, dayNow]);
  const compareVisible = useMemo(() => {
    if (!comparing || visible.length === 0) return [];
    const start = visible[0].date;
    const slice = sliceBars(compareBars, period).filter((bar) => bar.date >= start);
    return aggregate(slice, MAX_POINTS);
  }, [comparing, compareBars, visible, period]);

  const ready = visible.length > 0;
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(([entry]) => {
      const next = Math.round(entry.contentRect.width);
      if (next > 0) setWidth(next);
    });
    observer.observe(svg);
    return () => observer.disconnect();
  }, [ready]);

  if (error) {
    return (
      <section className="chart-card">
        <p className="login-error" role="alert">
          {error}
        </p>
      </section>
    );
  }
  if (!bars) {
    return (
      <section className="chart-card" aria-busy="true">
        <div role="status">
          <span className="visually-hidden">Loading chart…</span>
          <span className="chart-skeleton" />
        </div>
      </section>
    );
  }
  if (visible.length === 0) {
    return (
      <section className="chart-card">
        <p className="muted">No price history yet.</p>
      </section>
    );
  }

  const base = visible[0].close;
  const compareBase = compareVisible[0]?.close;
  // With a comparison both lines are shown as change since the period began.
  const value = (bar, origin) => (comparing ? bar.close / origin - 1 : bar.close);
  const lows = candles ? visible.map((bar) => bar.low) : visible.map((bar) => value(bar, base));
  const highs = candles ? visible.map((bar) => bar.high) : visible.map((bar) => value(bar, base));
  for (const bar of compareVisible) {
    lows.push(value(bar, compareBase));
    highs.push(value(bar, compareBase));
  }
  const rawMin = Math.min(...lows);
  const rawMax = Math.max(...highs);
  const pad = (rawMax - rawMin || Math.abs(rawMax) || 1) * 0.05;
  // Prices never go below zero, so don't pad the axis under it.
  const min = !comparing && rawMin >= 0 ? Math.max(rawMin - pad, 0) : rawMin - pad;
  const max = rawMax + pad;

  const t0 = dayView ? dayNow - DAY_MS : visible[0].time;
  const t1 = dayView ? dayNow : visible[visible.length - 1].time;
  const plotW = width - MARGIN.left - MARGIN.right;
  const plotH = plotHeight - MARGIN.top - MARGIN.bottom;
  // Candles and intraday lines are spaced evenly, one slot per bar, so nights, weekends and
  // holidays leave no gaps. Only the day view runs on real time.
  const slotted = candles || (hourlyPeriod && !dayView);
  const slots = slotted ? new Map(visible.map((bar, i) => [bar.time, i])) : null;
  const x = (time) =>
    slots?.has(time)
      ? MARGIN.left + ((slots.get(time) + 0.5) / visible.length) * plotW
      : MARGIN.left + (t1 === t0 ? plotW / 2 : ((time - t0) / (t1 - t0)) * plotW);
  const y = (v) => MARGIN.top + (1 - (v - min) / (max - min)) * plotH;
  const path = (series, origin) =>
    series
      .map(
        (bar, i) =>
          `${i === 0 ? 'M' : 'L'}${x(bar.time).toFixed(1)} ${y(value(bar, origin)).toFixed(1)}`,
      )
      .join(' ');

  const last = visible[visible.length - 1];
  const current = livePrice ?? last.close;
  const shown = hover != null && visible[hover] ? visible[hover] : last;
  const spanDays = (t1 - t0) / DAY_MS;
  const gain = last.close / base - 1;
  const compareLast = compareVisible[compareVisible.length - 1];
  const compareGain = compareLast ? compareLast.close / compareBase - 1 : 0;
  const axis = (v) => (comparing ? `${(v * 100).toFixed(0)}%` : price(v));
  const yTicks = Array.from({ length: TICKS }, (_, i) => min + ((max - min) * i) / (TICKS - 1));
  const xTicks = Array.from({ length: 5 }, (_, i) =>
    slotted ? visible[Math.round((i * (visible.length - 1)) / 4)].time : t0 + ((t1 - t0) * i) / 4,
  );
  const compareShown =
    hover != null && compareVisible.length > 0
      ? compareVisible[nearest(compareVisible, shown.time)]
      : null;
  const step = Math.min(plotW / visible.length, 48);

  const eventCounts = {};
  for (const event of events ?? []) eventCounts[event.type] = (eventCounts[event.type] ?? 0) + 1;
  const markers = eventsOn
    ? placeEvents(
        events.filter((event) => kinds.has(event.type)),
        visible,
        x,
        MARGIN.left + plotW,
        nearest,
      )
    : [];
  const openMarker = markers.find((marker) => marker.id === openId) ?? null;
  const toggleKind = (type) =>
    setKinds((current) => {
      const next = new Set(current);
      if (!next.delete(type)) next.add(type);
      return next;
    });

  function track(event) {
    const box = svgRef.current.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * width;
    setHover(
      slotted
        ? Math.min(
            Math.max(Math.floor(((px - MARGIN.left) / plotW) * visible.length), 0),
            visible.length - 1,
          )
        : nearest(visible, t0 + ((px - MARGIN.left) / plotW) * (t1 - t0)),
    );
  }

  return (
    <section className="chart-card" aria-label={`${symbol} price chart`}>
      <div className="chart-toolbar">
        {comparing ? (
          <span className="chart-chip">
            {compare.name || compare.symbol}
            <button
              type="button"
              aria-label={`Stop comparing with ${compare.symbol}`}
              onClick={() => setCompare(null)}
            >
              <BsX aria-hidden="true" />
            </button>
          </span>
        ) : (
          <>
            <div className="chart-modes" role="group" aria-label="Chart type">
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
            {!hourlyPeriod && <CompareSearch instrumentType={instrumentType} onPick={setCompare} />}
          </>
        )}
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
      <p className="chart-legend">
        <span className="chart-dot chart-dot-main" />
        <strong>{name || symbol}</strong>
        <span className={gain >= 0 ? 'cagr-up-text' : 'cagr-down-text'}>{change(gain)}</span>
        {comparing ? (
          <>
            <span className="muted">cumulative</span>
            <span className="chart-dot chart-dot-compare" />
            <strong>{compare.name || compare.symbol}</strong>
            <span className={compareGain >= 0 ? 'cagr-up-text' : 'cagr-down-text'}>
              {change(compareGain)}
            </span>
            <span className="muted">cumulative</span>
          </>
        ) : (
          <span className="chart-current">
            <span className="chart-dash" /> Current price: <strong>{price(current)}</strong>
          </span>
        )}
      </p>
      {compareError && (
        <p className="login-error" role="alert">
          {compareError}
        </p>
      )}
      <div className="key-events-stage">
        <svg
          ref={svgRef}
          className="chart-svg"
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-label={`${symbol} ${mode.toLowerCase()} chart, ${period}`}
          onMouseMove={track}
          onMouseLeave={() => setHover(null)}
        >
          <defs>
            <linearGradient id="chart-area" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="currentColor" stopOpacity="0.35" />
              <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
            </linearGradient>
          </defs>
          {yTicks.map((tick, i) => (
            // Keyed by position so the row glides to its new height when the scale changes.
            <g key={i} className="chart-tick" style={{ transform: `translateY(${y(tick)}px)` }}>
              <line className="chart-grid" x1={MARGIN.left} x2={width - MARGIN.right} />
              <text className="chart-axis" x={MARGIN.left - 8} y={4} textAnchor="end">
                {axis(tick)}
              </text>
            </g>
          ))}
          {comparing && min < 0 && max > 0 && (
            <line
              className="chart-zero"
              x1={MARGIN.left}
              x2={width - MARGIN.right}
              y1={y(0)}
              y2={y(0)}
            />
          )}
          {xTicks.map((time, i) => (
            <text
              key={time}
              className="chart-axis"
              x={x(time)}
              y={plotHeight - 8}
              textAnchor={i === 0 ? 'start' : i === 4 ? 'end' : 'middle'}
            >
              {dateLabel(time, spanDays)}
            </text>
          ))}
          {!comparing && !candles && (
            <line
              className="chart-current-line"
              x1={MARGIN.left}
              x2={width - MARGIN.right}
              style={{ transform: `translateY(${y(Math.min(Math.max(current, min), max))}px)` }}
            />
          )}
          <g key={`${symbol}-${mode}-${compare?.symbol ?? ''}`}>
            {/* Switching period only eases the new shape in, rather than replaying the draw-in. */}
            <g key={period} className="chart-switch">
              {mode === 'Area' && !comparing && (
                <path
                  className="chart-area chart-fade"
                  d={`${path(visible, base)} L${x(t1)} ${MARGIN.top + plotH} L${x(t0)} ${MARGIN.top + plotH} Z`}
                />
              )}
              {candles ? (
                <g className="chart-fade">
                  {visible.map((bar) => {
                    const top = y(Math.max(bar.open, bar.close));
                    const cx = x(bar.time);
                    return (
                      <g
                        key={bar.date}
                        className={bar.close >= bar.open ? 'chart-candle-up' : 'chart-candle-down'}
                      >
                        <line x1={cx} x2={cx} y1={y(bar.high)} y2={y(bar.low)} />
                        <rect
                          x={cx - step * 0.3}
                          width={step * 0.6}
                          y={top}
                          height={Math.max(y(Math.min(bar.open, bar.close)) - top, 1)}
                        />
                      </g>
                    );
                  })}
                </g>
              ) : (
                <path className="chart-line chart-reveal" d={path(visible, base)} />
              )}
              {compareVisible.length > 0 && (
                <path
                  className="chart-line chart-line-compare chart-fade"
                  d={path(compareVisible, compareBase)}
                />
              )}
            </g>
          </g>
          {hover != null && (
            <g className="chart-hover" pointerEvents="none">
              <line x1={x(shown.time)} x2={x(shown.time)} y1={MARGIN.top} y2={MARGIN.top + plotH} />
              <circle cx={x(shown.time)} cy={y(candles ? shown.close : value(shown, base))} r="4" />
            </g>
          )}
          {eventsOn && (
            <EventMarkers
              markers={markers}
              strip={plotHeight + STRIP_HEIGHT / 2}
              left={MARGIN.left}
              right={width - MARGIN.right}
              openId={openId}
              onOpen={setOpenId}
            />
          )}
        </svg>
        {openMarker && (
          <EventPopover
            marker={openMarker}
            position={Math.min(Math.max((openMarker.x / width) * 100, 18), 82)}
            onClose={() => setOpenId(null)}
          />
        )}
      </div>
      <p className="chart-readout">
        <strong>{shown.date}</strong>
        {comparing ? (
          <>
            <span>
              {symbol} {price(shown.close)}
            </span>
            {compareShown && (
              <span>
                {compare.symbol} {price(compareShown.close)}
              </span>
            )}
          </>
        ) : (
          <>
            <span>O {price(shown.open)}</span>
            <span>H {price(shown.high)}</span>
            <span>L {price(shown.low)}</span>
            <span>C {price(shown.close)}</span>
          </>
        )}
      </p>
      {events?.length > 0 && (
        <div className="key-events-bar">
          <button
            type="button"
            className="key-events-toggle"
            aria-pressed={showEvents}
            onClick={() => setShowEvents((on) => !on)}
          >
            <BsCalendar2Event aria-hidden="true" /> Key events
          </button>
          {showEvents && <EventFilters counts={eventCounts} kinds={kinds} onToggle={toggleKind} />}
        </div>
      )}
      {eventsError && (
        <p className="login-error" role="alert">
          {eventsError}
        </p>
      )}
    </section>
  );
}

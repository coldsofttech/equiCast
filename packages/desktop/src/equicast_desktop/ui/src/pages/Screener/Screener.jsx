import './Screener.css';
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { BsBoxArrowUpRight } from 'react-icons/bs';
import {
  getScreenerExchanges,
  getScreenerIndustries,
  getScreenerSectors,
  getTickerRequest,
  screenMarket,
} from '../../api/api.js';
import { useScreenerStatus } from '../../api/hooks/useScreenerStatus.js';
import { EmptyState } from '../../components/EmptyState/EmptyState.jsx';
import { PieProgress } from '../../components/PieProgress/PieProgress.jsx';
import { InstrumentIcon } from '../../components/InstrumentLabel/InstrumentLabel.jsx';
import { Sparkline } from '../../charts/sparkline/Sparkline.jsx';
import {
  EMPTY_FILTERS,
  MARKET_CAPS,
  PAGE_SIZE,
  PRESETS,
  REGIONS,
  SORTS,
  TYPES,
  activeChips,
  defaultSort,
  exchangeLabel,
  formatPrice,
  formatSize,
  toParams,
  typeInfo,
} from './screenerFilters.js';

const DEBOUNCE_MS = 400;

function NumberField({ label, field, filters, onChange }) {
  return (
    <label className="screener-field">
      <span>{label}</span>
      <input
        type="number"
        inputMode="decimal"
        step="any"
        value={filters[field]}
        onChange={(event) => onChange(field, event.target.value)}
      />
    </label>
  );
}

function SortHeader({ id, sort, onSort, children, align, className }) {
  const active = sort.key === id;
  const direction = sort.ascending ? 'ascending' : 'descending';
  return (
    <th scope="col" aria-sort={active ? direction : 'none'} className={[align, className].filter(Boolean).join(' ')}>
      <button type="button" className="screener-sort" onClick={() => onSort(id)}>
        {children}
        <span aria-hidden="true">{active ? (sort.ascending ? '▲' : '▼') : ''}</span>
      </button>
    </th>
  );
}

const PHASE_LABELS = {
  prices: 'Downloading prices',
  profiles: 'Looking up websites and growth',
  waiting: 'Paused to avoid limits, resuming',
};

/** Counts down the seconds a pause has left, between the updates of the status. */
function useCountdown(seconds) {
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    setLeft(seconds);
    if (!seconds) return undefined;
    const end = Date.now() + seconds * 1000;
    const timer = setInterval(
      () => setLeft(Math.max(0, Math.ceil((end - Date.now()) / 1000))),
      1000,
    );
    return () => clearInterval(timer);
  }, [seconds]);
  return left;
}

function clock(seconds) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

/** Where the Screener's local data stands, for the right of the title: a pie while it downloads. */
function DataStatus({ status, error, onRefresh }) {
  const pauseLeft = useCountdown(status?.resume_in ?? 0);
  if (error && !status) {
    return (
      <p className="login-error screener-data" role="alert">
        {error}
      </p>
    );
  }
  if (!status) return null;
  if (status.state === 'running') {
    return (
      <div className="screener-data" role="status">
        <PieProgress
          value={status.done}
          max={status.total}
          label="Refresh progress"
          paused={status.phase === 'waiting'}
        />
        <span>
          {PHASE_LABELS[status.phase] ?? PHASE_LABELS.prices}
          {status.phase === 'waiting' && pauseLeft > 0 ? ` in ${clock(pauseLeft)}` : ''}…{' '}
          {status.done.toLocaleString()} of {status.total.toLocaleString()}
        </span>
      </div>
    );
  }
  if (status.state === 'failed') {
    return (
      <div className="screener-data screener-alert" role="alert">
        <span className="screener-alert-icon" aria-hidden="true">
          !
        </span>
        <div className="screener-alert-text">
          <strong>
            {status.rate_limited ? 'Yahoo Finance is limiting requests' : 'The data refresh stopped'}
          </strong>
          <span>
            {status.rate_limited
              ? 'Too many requests were sent. The data downloaded so far is kept; try again in a few minutes.'
              : `${status.error ? `${status.error}. ` : ''}The data downloaded so far is kept.`}
          </span>
        </div>
        <button type="button" className="screener-alert-action" onClick={onRefresh}>
          Try again
        </button>
      </div>
    );
  }
  if (status.ready === 0) {
    return (
      <div className="screener-data" role="status">
        <span>The data has not been downloaded yet.</span>
        <button type="button" className="screener-clear" onClick={onRefresh}>
          Download now
        </button>
      </div>
    );
  }
  const when = status.last_completed ? new Date(status.last_completed).toLocaleString() : null;
  return (
    <p className="muted screener-data" role="status">
      {status.ready.toLocaleString()} instruments{when ? ` · updated ${when}` : ''}
    </p>
  );
}

/** Filters the market live and lists what matches, from the data kept on this computer. */
export function Screener() {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [sort, setSort] = useState(defaultSort(EMPTY_FILTERS.type));
  const [page, setPage] = useState(0);
  const [preset, setPreset] = useState('');
  // The title row scrolls away, so a slim copy of it stays at the top while it is out of view.
  const [compact, setCompact] = useState(false);
  const headRef = useRef(null);
  // The exchanges of what is being screened, with the type and region they were fetched for.
  const [exchanges, setExchanges] = useState({ key: '', list: [] });
  // The sectors of stocks, and the industries of the chosen sector (all of them if none is).
  const [sectors, setSectors] = useState([]);
  const [industries, setIndustries] = useState({ sector: '', list: [] });
  // What the last request returned, with the request it answered; a different request is pending.
  const [settled, setSettled] = useState({ key: '', body: null, error: '', requestUrl: '' });
  const { status, error: statusError, refresh } = useScreenerStatus();
  const info = typeInfo(filters.type);
  const exchangeKey = `${filters.type}|${filters.region}`;
  const params = toParams(filters, sort, page).toString();
  const busy = settled.key !== params;
  // New figures arrive while a refresh runs and when it ends, so the page is asked for again.
  const dataVersion = status?.state === 'running' ? status.done : (status?.last_completed ?? '');

  useEffect(() => {
    const node = headRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!info.exchange) return undefined;
    let current = true;
    getScreenerExchanges(filters.type, filters.region)
      .then((list) => {
        if (current) setExchanges({ key: exchangeKey, list });
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [exchangeKey, dataVersion, filters.type, filters.region, info.exchange]);

  useEffect(() => {
    if (!info.valuation) return undefined;
    let current = true;
    getScreenerSectors()
      .then((list) => {
        if (current) setSectors(list);
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [dataVersion, info.valuation]);

  useEffect(() => {
    if (!info.valuation) return undefined;
    let current = true;
    getScreenerIndustries(filters.sector)
      .then((list) => {
        if (current) setIndustries({ sector: filters.sector, list });
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [dataVersion, info.valuation, filters.sector]);

  useEffect(() => {
    let current = true;
    const timer = setTimeout(() => {
      const query = new URLSearchParams(params);
      screenMarket(query)
        .then(async (body) => {
          // Nothing matched a name or ticker, so offer to ask the community to add it.
          const text = query.get('q');
          const requestUrl =
            body.total === 0 && text
              ? await getTickerRequest(text, query.get('type'))
                  .then((request) => request.url)
                  .catch(() => '')
              : '';
          if (current) setSettled({ key: params, body, error: '', requestUrl });
        })
        .catch((err) => {
          if (current) setSettled({ key: params, body: null, error: err.message, requestUrl: '' });
        });
    }, DEBOUNCE_MS);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [params, dataVersion]);

  function change(field, value) {
    // An exchange belongs to a country, and an industry to a sector, so choosing another clears it.
    setFilters((current) => ({
      ...current,
      [field]: value,
      ...(field === 'region' ? { exchange: '' } : {}),
      ...(field === 'sector' ? { industry: '' } : {}),
    }));
    setPage(0);
    setPreset('');
  }

  function chooseType(code) {
    setFilters({ ...EMPTY_FILTERS, type: code });
    setSort(defaultSort(code));
    setPage(0);
    setPreset('');
  }

  function applyPreset(item) {
    setFilters({ ...EMPTY_FILTERS, type: filters.type, ...item.filters });
    setSort(item.sort);
    setPage(0);
    setPreset(item.id);
  }

  function reset() {
    setFilters({ ...EMPTY_FILTERS, type: filters.type });
    setSort(defaultSort(filters.type));
    setPage(0);
    setPreset('');
  }

  function changeSort(key) {
    setSort((current) =>
      current.key === key
        ? { key, ascending: !current.ascending }
        : { key, ascending: key === 'symbol' || key === 'name' },
    );
    setPage(0);
  }

  const chips = activeChips(filters);
  const result = settled.body;
  const error = settled.error;
  const total = result?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const rows = result?.rows ?? [];
  const presets = PRESETS.filter((item) => item.types.includes(filters.type));

  return (
    <section className="screener" aria-labelledby="screener-title">
      {compact && (
        <div className="screener-compact">
          <strong>Screener</strong>
          <DataStatus status={status} error={statusError} onRefresh={refresh} />
        </div>
      )}
      <div className="screener-head" ref={headRef}>
        <div>
          <h2 id="screener-title" className="page-title">
            Screener
          </h2>
          <p className="muted">
            Filter the market by size, valuation and movement. Results update as you change a
            filter.
          </p>
        </div>
        <DataStatus status={status} error={statusError} onRefresh={refresh} />
      </div>

      <div className="screener-tabs" role="group" aria-label="Type">
        {TYPES.map((item) => (
          <button
            key={item.code}
            type="button"
            aria-pressed={filters.type === item.code}
            onClick={() => chooseType(item.code)}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="screener-toolbar">
        <div className="screener-presets" role="group" aria-label="Preset screens">
          {presets.map((item) => (
            <button
              key={item.id}
              type="button"
              className="screener-preset"
              aria-pressed={preset === item.id}
              onClick={() => applyPreset(item)}
            >
              {item.label}
            </button>
          ))}
        </div>
        <p className="muted screener-count" role="status">
          {busy
            ? 'Searching…'
            : error
              ? ''
              : `${total.toLocaleString()} ${total === 1 ? 'match' : 'matches'}`}
        </p>
      </div>

      <div className="screener-layout">
        <form className="screener-filters" onSubmit={(event) => event.preventDefault()}>
          <div className="screener-filters-head">
            <h3>Filters</h3>
            <button type="button" className="screener-clear" onClick={reset}>
              Reset
            </button>
          </div>

          <label className="screener-field">
            <span>Ticker or name</span>
            <input
              id="screener-text"
              type="search"
              autoComplete="off"
              value={filters.text}
              onChange={(event) => change('text', event.target.value)}
            />
          </label>

          {info.region && (
            <label className="screener-field">
              <span>Region</span>
              <select value={filters.region} onChange={(event) => change('region', event.target.value)}>
                <option value="">All regions</option>
                {Object.entries(REGIONS).map(([code, name]) => (
                  <option key={code} value={code}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
          )}

          {info.exchange && (
            <label className="screener-field">
              <span>Exchange</span>
              <select
                value={filters.exchange}
                onChange={(event) => change('exchange', event.target.value)}
              >
                <option value="">All exchanges</option>
                {(exchanges.key === exchangeKey ? exchanges.list : []).map((item) => (
                  <option key={item.code} value={item.code}>
                    {exchangeLabel(item.code)} · {item.count.toLocaleString()}
                  </option>
                ))}
              </select>
            </label>
          )}

          {info.valuation && (
            <label className="screener-check">
              <input
                type="checkbox"
                checked={filters.duplicates === 'true'}
                onChange={(event) => change('duplicates', event.target.checked ? 'true' : '')}
              />
              <span>Include other exchanges&apos; listings of the same company</span>
            </label>
          )}

          {info.valuation && (
            <>
              <label className="screener-field">
                <span>Sector</span>
                <select
                  value={filters.sector}
                  onChange={(event) => change('sector', event.target.value)}
                >
                  <option value="">All sectors</option>
                  {sectors.map((item) => (
                    <option key={item.name} value={item.name}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="screener-field">
                <span>Industry</span>
                <select
                  value={filters.industry}
                  onChange={(event) => change('industry', event.target.value)}
                >
                  <option value="">All industries</option>
                  {(industries.sector === filters.sector ? industries.list : []).map((item) => (
                    <option key={item.name} value={item.name}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </label>
            </>
          )}

          {info.cap && (
            <label className="screener-field">
              <span>{info.cap}</span>
              <select
                value={filters.marketCapMin}
                onChange={(event) => change('marketCapMin', event.target.value)}
              >
                {MARKET_CAPS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
            </label>
          )}

          <div className="screener-pair">
            <NumberField label="Price from" field="priceMin" filters={filters} onChange={change} />
            <NumberField label="Price to" field="priceMax" filters={filters} onChange={change} />
          </div>
          <div className="screener-pair">
            <NumberField label="Change from (%)" field="changeMin" filters={filters} onChange={change} />
            <NumberField label="Change to (%)" field="changeMax" filters={filters} onChange={change} />
          </div>
          {info.valuation && (
            <>
              <NumberField label="P/E at most" field="peMax" filters={filters} onChange={change} />
              <NumberField
                label="Dividend yield at least (%)"
                field="yieldMin"
                filters={filters}
                onChange={change}
              />
              <NumberField
                label="1-year growth at least (%)"
                field="cagrMin"
                filters={filters}
                onChange={change}
              />
            </>
          )}
        </form>

        <div className="screener-results">
          {chips.length > 0 && (
            <ul className="screener-chips" aria-label="Active filters">
              {chips.map((chip) => (
                <li key={chip.field}>
                  <button
                    type="button"
                    className="screener-chip"
                    aria-label={`Remove filter ${chip.label}`}
                    onClick={() => change(chip.field, '')}
                  >
                    {chip.label} <span aria-hidden="true">✕</span>
                  </button>
                </li>
              ))}
              <li>
                <button type="button" className="screener-clear" onClick={reset}>
                  Clear all
                </button>
              </li>
            </ul>
          )}

          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}

          {!error && !busy && rows.length === 0 && (
            <EmptyState
              title="No matches"
              description={
                status?.ready === 0
                  ? 'The data is still being downloaded. Results appear as it arrives.'
                  : 'Try loosening a filter, or start again from a preset.'
              }
              action="Reset filters"
              onAction={reset}
            />
          )}
          {!error && !busy && rows.length === 0 && settled.requestUrl && (
            <p className="muted screener-request">
              Can&apos;t find it?{' '}
              <a
                className="profile-link isin-panel-link"
                href={settled.requestUrl}
                target="_blank"
                rel="noopener noreferrer"
              >
                Request this ticker on GitHub
                <BsBoxArrowUpRight aria-hidden="true" />
              </a>
            </p>
          )}

          {rows.length > 0 && (
            <div className="screener-table-wrap" aria-busy={busy}>
              <table className="screener-table">
                <caption className="visually-hidden">
                  Screener results, sorted by {SORTS[sort.key]}
                </caption>
                <thead>
                  <tr>
                    <SortHeader id="symbol" sort={sort} onSort={changeSort}>
                      Instrument
                    </SortHeader>
                    <SortHeader id="price" sort={sort} onSort={changeSort} align="num">
                      Price
                    </SortHeader>
                    <SortHeader id="change" sort={sort} onSort={changeSort} align="num">
                      Day change
                    </SortHeader>
                    {info.valuation && (
                      <th scope="col" className="screener-cagr">
                        <span className="visually-hidden">1-year trend</span>
                      </th>
                    )}
                    {info.valuation && (
                      <SortHeader
                        id="cagr"
                        sort={sort}
                        onSort={changeSort}
                        align="num"
                        className="screener-cagr"
                      >
                        1-year growth
                      </SortHeader>
                    )}
                    {info.cap && (
                      <SortHeader id="market_cap" sort={sort} onSort={changeSort} align="num">
                        {info.cap}
                      </SortHeader>
                    )}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.symbol}>
                      <td>
                        <Link
                          className="screener-link"
                          to={`/holdings/${encodeURIComponent(row.symbol)}`}
                        >
                          <InstrumentIcon
                            url={row.icon_url}
                            symbol={row.symbol}
                            type={row.instrument_type}
                          />
                          <strong>{row.symbol}</strong>
                          <span className="muted screener-name">{row.name}</span>
                        </Link>
                      </td>
                      <td className="num">{formatPrice(row.price, row.currency)}</td>
                      <td
                        className={`num ${row.change_percent == null ? '' : row.change_percent >= 0 ? 'screener-up' : 'screener-down'}`}
                      >
                        {row.change_percent == null
                          ? '—'
                          : `${row.change_percent >= 0 ? '+' : ''}${row.change_percent.toFixed(2)}%`}
                      </td>
                      {info.valuation && (
                        <td
                          className={`screener-cagr ${row.cagr == null ? '' : row.cagr >= 0 ? 'screener-up' : 'screener-down'}`}
                        >
                          <Sparkline values={row.trend} label={`${row.symbol} price over the last year`} />
                        </td>
                      )}
                      {info.valuation && (
                        <td
                          className={`num screener-cagr ${row.cagr == null ? '' : row.cagr >= 0 ? 'screener-up' : 'screener-down'}`}
                        >
                          {row.cagr == null
                            ? '—'
                            : `${row.cagr >= 0 ? '+' : ''}${row.cagr.toFixed(2)}%`}
                        </td>
                      )}
                      {info.cap && <td className="num">{formatSize(row.market_cap_usd)}</td>}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {total > PAGE_SIZE && (
            <nav className="screener-pager" aria-label="Pages">
              <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>
                Previous
              </button>
              <span className="muted">
                Page {page + 1} of {pages}
              </span>
              <button type="button" disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>
                Next
              </button>
            </nav>
          )}
        </div>
      </div>
    </section>
  );
}

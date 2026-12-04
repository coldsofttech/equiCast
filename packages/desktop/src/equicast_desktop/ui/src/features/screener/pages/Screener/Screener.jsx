import './Screener.css';
import { useState } from 'react';
import { useScreenerStatus } from '../../../../api/screener/index.js';
import { DataStatus } from '../../components/DataStatus/DataStatus.jsx';
import { ScreenerFilters } from '../../components/ScreenerFilters/ScreenerFilters.jsx';
import { ScreenerResults } from '../../components/ScreenerResults/ScreenerResults.jsx';
import { useOutOfView } from '../../hooks/useOutOfView.js';
import { useScreenerData } from '../../hooks/useScreenerData.js';
import {
  EMPTY_FILTERS,
  PRESETS,
  TYPES,
  activeChips,
  defaultSort,
  typeInfo,
} from '../../helpers/screenerFilters.js';

/** Filters the market live and lists what matches, from the data kept on this computer. */
export function Screener() {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [sort, setSort] = useState(defaultSort(EMPTY_FILTERS.type));
  const [page, setPage] = useState(0);
  const [preset, setPreset] = useState('');
  // The title row scrolls away, so a slim copy of it stays at the top while it is out of view.
  const [headRef, compact] = useOutOfView();
  const { status, error: statusError, refresh } = useScreenerStatus();
  const data = useScreenerData({ filters, sort, page, status });
  const info = typeInfo(filters.type);

  /**
   * @param {string} field
   * @param {string} value
   */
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

  /** @param {string} code */
  function chooseType(code) {
    setFilters({ ...EMPTY_FILTERS, type: code });
    setSort(defaultSort(code));
    setPage(0);
    setPreset('');
  }

  /** @param {(typeof PRESETS)[number]} item */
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

  /** @param {string} key */
  function changeSort(key) {
    setSort((current) =>
      current.key === key
        ? { key, ascending: !current.ascending }
        : { key, ascending: key === 'symbol' || key === 'name' },
    );
    setPage(0);
  }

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
          {data.busy
            ? 'Searching…'
            : data.error
              ? ''
              : `${data.total.toLocaleString()} ${data.total === 1 ? 'match' : 'matches'}`}
        </p>
      </div>

      <div className="screener-layout">
        <ScreenerFilters
          filters={filters}
          info={info}
          exchanges={data.exchanges}
          sectors={data.sectors}
          industries={data.industries}
          onChange={change}
          onReset={reset}
        />
        <ScreenerResults
          chips={activeChips(filters)}
          rows={data.rows}
          total={data.total}
          error={data.error}
          busy={data.busy}
          requestUrl={data.requestUrl}
          downloading={status?.ready === 0}
          sort={sort}
          info={info}
          page={page}
          onChange={change}
          onReset={reset}
          onSort={changeSort}
          onPage={setPage}
        />
      </div>
    </section>
  );
}

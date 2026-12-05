import './Screener.css';
import { useCallback, useEffect, useState } from 'react';
import { BsGear } from 'react-icons/bs';
import { getScreenerScope, useScreenerStatus } from '../../../../api/screener/index.js';
import { updateSettings } from '../../../../api/users/index.js';
import { ActiveFilters } from '../../components/ActiveFilters/ActiveFilters.jsx';
import { DataStatus } from '../../components/DataStatus/DataStatus.jsx';
import { ScopePanel } from '../../components/ScopePanel/ScopePanel.jsx';
import { ScreenerFilters } from '../../components/ScreenerFilters/ScreenerFilters.jsx';
import { ScreenerResults } from '../../components/ScreenerResults/ScreenerResults.jsx';
import { useOutOfView } from '../../hooks/useOutOfView.js';
import { useScreenerData } from '../../hooks/useScreenerData.js';
import { hidesSome, settingsWith, showAllLabel } from '../../helpers/scope.js';
import {
  EMPTY_FILTERS,
  PRESETS,
  TYPES,
  activeChips,
  defaultSort,
  typeInfo,
} from '../../helpers/screenerFilters.js';

/**
 * Filters the market live and lists what matches, from the data kept on this computer. Securities
 * outside the user's scope have a price only, so they are left out unless the user asks for them.
 * @param {{ user?: { id: number, screener_show_all?: boolean } | null, onSaved?: (user: any) => void }} props
 */
export function Screener({ user = null, onSaved = () => {} }) {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [sort, setSort] = useState(defaultSort(EMPTY_FILTERS.type));
  const [page, setPage] = useState(0);
  const [preset, setPreset] = useState('');
  const [scopeOpen, setScopeOpen] = useState(false);
  // The title row scrolls away, so a slim copy of it stays at the top while it is out of view.
  const [headRef, compact] = useOutOfView();
  // Whether securities outside the scope are listed too; remembered for the user.
  const [showAll, setShowAll] = useState(Boolean(user?.screener_show_all));
  const [showAllError, setShowAllError] = useState('');
  const { status, error: statusError, refresh, reload } = useScreenerStatus();
  // The server leaves the scope out of the screen when it is everything or nothing is ready yet.
  const data = useScreenerData({ filters, sort, page, status, inScopeOnly: !showAll });
  const info = typeInfo(filters.type);
  // How many years back growth and charts reach, as chosen in the scope panel.
  const [growthYears, setGrowthYears] = useState(1);
  const loadGrowthYears = useCallback(() => {
    getScreenerScope()
      .then((scope) => setGrowthYears(scope.growth_years ?? 1))
      .catch(() => {});
  }, []);
  useEffect(loadGrowthYears, [loadGrowthYears]);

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

  /** @param {boolean} next */
  async function chooseShowAll(next) {
    setShowAll(next);
    setPage(0);
    setShowAllError('');
    if (!user) return;
    try {
      onSaved(await updateSettings(user.id, settingsWith(user, next)));
    } catch (err) {
      setShowAll(!next);
      setShowAllError(err instanceof Error ? err.message : String(err));
    }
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

  const scoped = hidesSome(status);
  const hidingSome = scoped && !showAll;
  const presets = PRESETS.filter((item) => item.types.includes(filters.type));

  return (
    <section className="screener" aria-labelledby="screener-title">
      {compact && (
        <div className="screener-compact">
          <strong>Screener</strong>
          <DataStatus
            status={status}
            error={statusError}
            hidingSome={hidingSome}
            onRefresh={refresh}
          />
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
        <div className="screener-head-side">
          <DataStatus
            status={status}
            error={statusError}
            hidingSome={hidingSome}
            onRefresh={refresh}
          />
          <button
            type="button"
            className="icon-button"
            aria-label="Screener scope"
            title="Choose which securities get growth and charts"
            onClick={() => setScopeOpen(true)}
          >
            <BsGear aria-hidden="true" />
          </button>
        </div>
      </div>
      {scopeOpen && (
        <ScopePanel
          onClose={() => setScopeOpen(false)}
          onStarted={reload}
          onSaved={() => {
            reload();
            loadGrowthYears();
          }}
        />
      )}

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
        {scoped && status && (
          <label className="screener-show-all">
            <input
              type="checkbox"
              checked={showAll}
              onChange={(event) => chooseShowAll(event.target.checked)}
            />
            {showAllLabel(status.ready)}
          </label>
        )}
        <p className="muted screener-count" role="status">
          {data.busy
            ? 'Searching…'
            : data.error
              ? ''
              : `${data.total.toLocaleString()} ${data.total === 1 ? 'match' : 'matches'}`}
        </p>
      </div>

      {showAllError && (
        <p className="login-error" role="alert">
          {showAllError}
        </p>
      )}
      {(!scoped || showAll) && status && status.ready > 0 && status.growth < status.ready && (
        <p className="muted screener-growth">
          {status.growth.toLocaleString()} of {status.ready.toLocaleString()} securities have growth
          and a chart; the growth filter and sort only see those. Choose more with the gear.
        </p>
      )}

      <ActiveFilters chips={activeChips(filters, growthYears)} onChange={change} onReset={reset} />

      <div className="screener-layout">
        <ScreenerFilters
          filters={filters}
          info={info}
          growthYears={growthYears}
          exchanges={data.exchanges}
          sectors={data.sectors}
          industries={data.industries}
          families={data.families}
          categories={data.categories}
          onChange={change}
          onReset={reset}
        />
        <ScreenerResults
          rows={data.rows}
          total={data.total}
          error={data.error}
          busy={data.busy}
          requestUrl={data.requestUrl}
          downloading={status?.ready === 0}
          sort={sort}
          info={info}
          growthYears={growthYears}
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

import './AllocationEditor.css';
import { useCallback, useEffect, useRef, useState } from 'react';
import { BsChevronDown, BsPlusLg, BsTrash } from 'react-icons/bs';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import {
  InstrumentIcon,
  TypeBadge,
} from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { AllocationChart, sliceColor } from '../AllocationChart/AllocationChart.jsx';
import { HoldingSearch } from '../../../../shared/components/HoldingSearch/HoldingSearch.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import {
  FULL,
  fromHundredths,
  scaleToFull,
  splitEvenly,
  toHundredths,
} from '../../utils/allocation.js';

/** The allocation a symbol starts with when it is added to the pie. */
const NEW_ROW_PCT = '10';

/**
 * @typedef {{ symbol: string, target_pct: number, quantity: number, value: number | null,
 *   actual_pct: number | null }} EditableHolding
 * @typedef {{ name?: string, icon_url?: string, instrument_type?: string }} Instrument
 * @typedef {{ symbol: string, text: string, quantity: number } & Instrument} Row
 */

/**
 * Edit a pie's allocations: add, remove and change rows, with a live total. Save stays disabled
 * until the total is exactly 100% (an empty pie is allowed).
 *
 * @param {object} props
 * @param {EditableHolding[]} props.holdings The pie's current holdings.
 * @param {(allocations: {symbol: string, target_pct: number}[]) => Promise<void>} props.onSave
 * @param {() => void} props.onCancel
 * @param {Record<string, Instrument>} [props.instruments] Name, icon and type by ticker.
 */
export function AllocationEditor({ holdings, onSave, onCancel, instruments = {} }) {
  const [rows, setRows] = useState(
    /** @type {Row[]} */ (
      holdings.map((item) => ({
        symbol: item.symbol,
        text: item.target_pct.toFixed(2),
        quantity: item.quantity,
        ...instruments[item.symbol],
      }))
    ),
  );
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(/** @type {HTMLDivElement | null} */ (null));
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const closeSearch = useCallback(() => setAdding(false), []);

  // Close the rebalance menu on an outside click or Escape.
  useEffect(() => {
    if (!menuOpen) return undefined;
    /** @param {MouseEvent} event */
    const onClick = (event) => {
      if (!menuRef.current?.contains(/** @type {Node} */ (event.target))) setMenuOpen(false);
    };
    /** @param {KeyboardEvent} event */
    const onKey = (event) => {
      if (event.key === 'Escape') setMenuOpen(false);
    };
    document.addEventListener('mousedown', onClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onClick);
      document.removeEventListener('keydown', onKey);
    };
  }, [menuOpen]);

  const parsed = rows.map((row) => toHundredths(row.text));
  const valid = parsed.every((value) => value !== null && value > 0 && value <= FULL);
  const total = parsed.reduce((sum, value) => sum + (value ?? 0), 0);
  const gap = FULL - total;
  const canSave = !busy && valid && (rows.length === 0 || gap === 0);

  /** @param {number} index @param {string} text */
  const setText = (index, text) =>
    setRows((current) => current.map((row, i) => (i === index ? { ...row, text } : row)));

  /** @param {{symbol: string} & Instrument} item */
  function add(item) {
    const symbol = item.symbol.trim().toUpperCase();
    if (rows.some((row) => row.symbol.toUpperCase() === symbol)) {
      setError(`${symbol} is already in this pie`);
    } else {
      setError('');
      setRows((current) => [
        ...current,
        {
          symbol,
          text: NEW_ROW_PCT,
          quantity: 0,
          name: item.name,
          icon_url: item.icon_url,
          instrument_type: item.instrument_type,
        },
      ]);
    }
    closeSearch();
  }

  const hasValue = holdings.some((item) => (item.value ?? 0) > 0);
  const modes = [
    { id: 'proportional', label: 'Proportional', hint: 'Scale the current allocations to 100%.' },
    { id: 'equal', label: 'Equal split', hint: 'Give every holding the same allocation.' },
    {
      id: 'actuals',
      label: 'Match actuals',
      hint: hasValue
        ? 'Set targets from the current actual weights.'
        : 'Needs a holding with a value.',
      disabled: !hasValue,
    },
  ];

  /**
   * @param {string} mode
   * @returns {number[] | null} The new allocations in hundredths, or null if none apply.
   */
  function rebalanced(mode) {
    if (mode === 'equal') return splitEvenly(rows.length);
    if (mode === 'actuals') {
      const actual = new Map(holdings.map((item) => [item.symbol, item.actual_pct ?? 0]));
      return scaleToFull(rows.map((row) => Math.round((actual.get(row.symbol) ?? 0) * 100)));
    }
    const amounts = parsed.filter((value) => value !== null);
    return amounts.length === parsed.length ? scaleToFull(amounts) : null;
  }

  /** @param {string} mode */
  function rebalance(mode) {
    setMenuOpen(false);
    const next = rebalanced(mode);
    if (next === null) {
      setError('Nothing to rebalance: the allocations do not add up to a positive total.');
      return;
    }
    setError('');
    setRows((current) =>
      next.map((value, i) => ({
        .../** @type {Row} */ (current.at(i)),
        text: fromHundredths(value),
      })),
    );
  }

  async function save() {
    setError('');
    setBusy(true);
    try {
      await onSave(
        rows.map((row, i) => ({ symbol: row.symbol, target_pct: (parsed.at(i) ?? 0) / 100 })),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  let summary = 'Total 100.00%';
  if (rows.length > 0 && gap > 0) summary = `Total ${fromHundredths(total)}%`;
  if (gap < 0) summary = `Total ${fromHundredths(total)}%`;
  let summaryHint = 'The allocations add up to 100%.';
  if (rows.length > 0 && gap > 0) summaryHint = `${fromHundredths(gap)}% left to allocate`;
  if (gap < 0) summaryHint = `${fromHundredths(-gap)}% over`;

  const slices = rows.map((row, i) => ({ symbol: row.symbol, pct: (parsed.at(i) ?? 0) / 100 }));

  return (
    <div className="allocation-editor">
      {rows.length === 0 ? (
        <div className="profile-card">
          <EmptyState
            title="No holdings in this pie"
            description="Add a holding to start setting its target allocation."
            action="Add holding"
            onAction={() => setAdding(true)}
          />
        </div>
      ) : (
        <>
          <div className="allocation-toolbar">
            <p
              className={canSave ? 'chip allocation-total' : 'chip allocation-total is-off'}
              role="status"
              title={summaryHint}
            >
              {summary}
            </p>
            <div className="allocation-toolbar-actions">
              <div className="allocation-menu" ref={menuRef}>
                <button
                  type="button"
                  className="button-outline allocation-menu-button"
                  aria-haspopup="menu"
                  aria-expanded={menuOpen}
                  title="Set every allocation automatically"
                  onClick={() => setMenuOpen((open) => !open)}
                >
                  Auto-rebalance
                  <BsChevronDown aria-hidden="true" />
                </button>
                {menuOpen && (
                  <ul className="allocation-menu-list" role="menu">
                    {modes.map((item) => (
                      <li key={item.id} role="none">
                        <button
                          type="button"
                          role="menuitem"
                          className="allocation-menu-item"
                          title={item.hint}
                          disabled={item.disabled}
                          onClick={() => rebalance(item.id)}
                        >
                          {item.label}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <button
                type="button"
                className="button-outline allocation-add"
                onClick={() => setAdding(true)}
              >
                <BsPlusLg aria-hidden="true" />
                Add holding
              </button>
            </div>
          </div>

          <div className="allocation-body">
            <ul className="holding-list">
              {rows.map((row, index) => (
                <li key={row.symbol} className="profile-card holding-item allocation-row">
                  <span
                    className="allocation-dot"
                    style={{ background: sliceColor(index) }}
                    aria-hidden="true"
                  />
                  <span className="instrument-name allocation-instrument">
                    <InstrumentIcon
                      url={row.icon_url}
                      symbol={row.symbol}
                      type={row.instrument_type}
                    />
                    <strong>{row.symbol}</strong>
                    {row.name && <span className="muted">{row.name}</span>}
                    <TypeBadge type={row.instrument_type} />
                  </span>
                  <span className="allocation-input">
                    <input
                      id={`allocation-${row.symbol}`}
                      type="text"
                      inputMode="decimal"
                      aria-label={`${row.symbol} allocation in percent`}
                      value={row.text}
                      aria-invalid={parsed.at(index) === null || parsed.at(index) === 0}
                      onChange={(event) => setText(index, event.target.value)}
                    />
                    <span className="allocation-suffix" aria-hidden="true">
                      %
                    </span>
                  </span>
                  <button
                    type="button"
                    className="icon-button icon-button-danger"
                    aria-label={`Remove ${row.symbol}`}
                    title={
                      row.quantity > 0
                        ? 'Export its quantity before removing it'
                        : `Remove ${row.symbol}`
                    }
                    disabled={row.quantity > 0}
                    onClick={() => setRows((current) => current.filter((_, i) => i !== index))}
                  >
                    <BsTrash aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
            <div className="profile-card allocation-chart-card">
              <AllocationChart slices={slices} />
            </div>
          </div>
        </>
      )}

      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button type="button" className="button-primary" disabled={!canSave} onClick={save}>
          Save allocations
        </button>
        <button type="button" className="button-outline" onClick={onCancel}>
          Cancel
        </button>
      </div>

      <Spotlight open={adding} label="Add holding" onClose={closeSearch}>
        <HoldingSearch onSelect={add} />
      </Spotlight>
    </div>
  );
}

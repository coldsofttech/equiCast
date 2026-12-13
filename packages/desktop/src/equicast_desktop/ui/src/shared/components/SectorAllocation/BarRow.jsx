import { percentText } from '../../../utils/percent.js';

/**
 * One group's bar. It is a button when there is something to open.
 * @param {object} props
 * @param {string} props.name
 * @param {number} props.percent
 * @param {number | null} [props.shown] The share to print, rounded so a list adds up to 100.
 * @param {string} [props.ticker] Shown after the name, which truncates to keep it in view.
 * @param {string} [props.chip] A short tag after the ticker, such as how it is held.
 * @param {boolean} [props.selected]
 * @param {boolean} [props.light]
 * @param {string} [props.title] Shown as a tooltip on a bar that can be opened.
 * @param {() => void} [props.onSelect]
 */
export function BarRow({
  name,
  percent,
  shown,
  ticker,
  chip,
  selected = false,
  light = false,
  title,
  onSelect,
}) {
  const bar = (
    <>
      {chip ? (
        <span className="sector-allocation__held">
          <span className="sector-allocation__name" title={name}>
            {name}
          </span>
          {ticker && <span className="sector-allocation__ticker">{ticker}</span>}
          <span className="sector-allocation__chip">{chip}</span>
        </span>
      ) : (
        <span className="sector-allocation__name">{name}</span>
      )}
      <span className="sector-allocation__track">
        <span
          className={`sector-allocation__bar${light ? ' sector-allocation__bar--light' : ''}`}
          style={{ width: `${Math.max(percent, 1)}%` }}
        />
      </span>
      <span className="sector-allocation__percent">
        {shown != null ? `${shown.toFixed(1)}%` : percentText(percent)}
      </span>
    </>
  );
  const row = `sector-allocation__row${chip ? ' sector-allocation__row--held' : ''}`;
  return onSelect ? (
    <button
      type="button"
      className={`${row}${selected ? ' sector-allocation__row--selected' : ''}`}
      aria-pressed={selected}
      title={title}
      onClick={onSelect}
    >
      {bar}
    </button>
  ) : (
    <div className={row}>{bar}</div>
  );
}

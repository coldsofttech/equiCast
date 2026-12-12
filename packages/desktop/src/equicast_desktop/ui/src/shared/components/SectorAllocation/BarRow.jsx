import { percentText } from '../../../utils/percent.js';

/**
 * One group's bar. It is a button when there is something to open.
 * @param {object} props
 * @param {string} props.name
 * @param {number} props.percent
 * @param {number | null} [props.shown] The share to print, rounded so a list adds up to 100.
 * @param {string} [props.note] Said after the name, such as how it is held.
 * @param {boolean} [props.selected]
 * @param {boolean} [props.light]
 * @param {() => void} [props.onSelect]
 */
export function BarRow({ name, percent, shown, note, selected = false, light = false, onSelect }) {
  const bar = (
    <>
      <span className="sector-allocation__name">
        {name}
        {note && <span className="sector-allocation__note"> {note}</span>}
      </span>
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
  return onSelect ? (
    <button
      type="button"
      className={`sector-allocation__row${selected ? ' sector-allocation__row--selected' : ''}`}
      aria-pressed={selected}
      onClick={onSelect}
    >
      {bar}
    </button>
  ) : (
    <div className="sector-allocation__row">{bar}</div>
  );
}

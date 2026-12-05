import './ActiveFilters.css';

/**
 * The filters in use as chips, each removable, with a way to clear them all; nothing without any.
 * @param {{
 *   chips: {field: string, label: string}[],
 *   onChange: (field: string, value: string) => void,
 *   onReset: () => void,
 * }} props
 */
export function ActiveFilters({ chips, onChange, onReset }) {
  if (chips.length === 0) return null;
  return (
    <ul className="screener-chips" aria-label="Active filters">
      {chips.map((chip) => (
        <li key={chip.field}>
          <button
            type="button"
            className="screener-chip"
            aria-label={`Remove filter ${chip.label}`}
            onClick={() => onChange(chip.field, '')}
          >
            {chip.label} <span aria-hidden="true">✕</span>
          </button>
        </li>
      ))}
      <li>
        <button type="button" className="screener-clear" onClick={onReset}>
          Clear all
        </button>
      </li>
    </ul>
  );
}

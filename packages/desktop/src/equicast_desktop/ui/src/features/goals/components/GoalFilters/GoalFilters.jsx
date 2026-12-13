import '../../../../styles/filterPanel.css';
import { PURPOSES, STATUS_LABELS } from '../../../../utils/goals.js';

/**
 * The panel that chooses which goals are shown.
 *
 * @param {object} props
 * @param {import('../../utils/view.js').GoalFilterValues} props.filters
 * @param {[string, string][]} props.funding The accounts and pies that fund a goal.
 * @param {(changes: object) => void} props.onChange
 * @param {() => void} props.onReset
 */
export function GoalFilters({ filters, funding, onChange, onReset }) {
  const values = new Map(Object.entries(filters));
  /** @param {string} key */
  const bind = (key) => ({
    value: values.get(key),
    onChange: (event) => onChange({ [key]: event.target.value }),
  });
  /** @param {string} label @param {string} key @param {[string, string][]} options */
  const select = (label, key, options) => (
    <label className="filter-field">
      {label}
      <select {...bind(key)}>
        <option value="">Any</option>
        {options.map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );
  /** @param {string} label @param {string} key @param {object} input */
  const field = (label, key, input) => (
    <label className="filter-field">
      {label}
      <input {...input} {...bind(key)} />
    </label>
  );
  const percent = { type: 'number', min: 0, step: 'any' };
  return (
    <form
      className="filter-panel"
      aria-label="Goal filters"
      onSubmit={(event) => event.preventDefault()}
    >
      <div className="filter-panel-head">
        <h3>Filters</h3>
        <button type="button" className="filter-clear" onClick={onReset}>
          Reset
        </button>
      </div>
      {field('Search', 'search', { type: 'search', placeholder: 'Goal name' })}
      {select('Status', 'status', Object.entries(STATUS_LABELS))}
      {select(
        'Purpose',
        'purpose',
        PURPOSES.map(({ value, label }) => [value, label]),
      )}
      {select('Funded by', 'source', funding)}
      <div className="filter-pair">
        {field('Min progress %', 'minProgress', percent)}
        {field('Max progress %', 'maxProgress', percent)}
      </div>
      {field('Target date from', 'from', { type: 'date' })}
      {field('Target date to', 'to', { type: 'date' })}
      <label className="filter-check">
        <input
          type="checkbox"
          checked={filters.showClosed}
          onChange={(event) => onChange({ showClosed: event.target.checked })}
        />
        Show achieved / archived
      </label>
    </form>
  );
}

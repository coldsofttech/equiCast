import { useId, useState } from 'react';
import { SCOPE_FIELDS, fieldInfo, valueLabel } from '../../helpers/scope.js';

/**
 * One include rule: the field it matches on, the values chosen (as chips with how many securities
 * have each) and a way to add more. A security matches the rule if it has any of the values.
 * @param {{
 *   rule: {id: number, field: string, values: string[]},
 *   position: number,
 *   choices: {value: string, count: number}[],
 *   detailsReady: boolean,
 *   onChange: (changes: Partial<{field: string, values: string[]}>) => void,
 *   onRemove: () => void,
 * }} props
 */
export function ScopeRuleCard({ rule, position, choices, detailsReady, onChange, onRemove }) {
  const noteId = useId();
  const [typed, setTyped] = useState('');
  const info = fieldInfo(rule.field);
  const waiting = Boolean(info.needsDetails) && !detailsReady;
  const counts = new Map(choices.map((item) => [item.value, item.count]));
  const left = choices.filter((item) => !rule.values.includes(item.value));

  /** @param {string} value */
  const add = (value) => value && onChange({ values: [...rule.values, value] });
  /** @param {string} value */
  const remove = (value) => onChange({ values: rule.values.filter((item) => item !== value) });

  function addTickers() {
    const found = typed
      .split(/[\s,;]+/)
      .map((item) => item.trim().toUpperCase())
      .filter(Boolean);
    onChange({ values: [...new Set([...rule.values, ...found])] });
    setTyped('');
  }

  return (
    <li className="scope-rule">
      <div className="scope-rule-head">
        <select
          aria-label={`Field of rule ${position}`}
          value={rule.field}
          onChange={(event) => onChange({ field: event.target.value, values: [] })}
        >
          {SCOPE_FIELDS.map((item) => (
            <option key={item.field} value={item.field}>
              {item.label}
            </option>
          ))}
        </select>
        <button type="button" className="scope-remove" onClick={onRemove}>
          Remove rule {position}
        </button>
      </div>

      {rule.values.length > 0 && (
        <ul className="scope-chips" aria-label={`${info.label} chosen in rule ${position}`}>
          {rule.values.map((value) => {
            const count = counts.get(value);
            const label = valueLabel(rule.field, value);
            return (
              <li key={value}>
                <button
                  type="button"
                  className="scope-chip"
                  aria-label={`Remove ${label}`}
                  onClick={() => remove(value)}
                >
                  {label}
                  {count === undefined ? '' : ` · ${count.toLocaleString()}`}{' '}
                  <span aria-hidden="true">✕</span>
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {rule.field === 'tickers' ? (
        <div className="scope-add">
          <input
            type="text"
            aria-label={`Tickers to add to rule ${position}`}
            placeholder="AAPL, MSFT"
            autoComplete="off"
            value={typed}
            onChange={(event) => setTyped(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault();
                addTickers();
              }
            }}
          />
          <button type="button" className="button-outline" onClick={addTickers}>
            Add
          </button>
        </div>
      ) : (
        <div className="scope-add">
          <select
            aria-label={`Add to rule ${position}`}
            aria-describedby={waiting ? noteId : undefined}
            disabled={waiting}
            value=""
            onChange={(event) => add(event.target.value)}
          >
            <option value="">Add a {info.label.toLowerCase()}…</option>
            {left.map((item) => (
              <option key={item.value} value={item.value}>
                {valueLabel(rule.field, item.value)} · {item.count.toLocaleString()}
              </option>
            ))}
          </select>
        </div>
      )}
      {waiting && (
        <p id={noteId} className="muted scope-note">
          Available after the first download.
        </p>
      )}
    </li>
  );
}

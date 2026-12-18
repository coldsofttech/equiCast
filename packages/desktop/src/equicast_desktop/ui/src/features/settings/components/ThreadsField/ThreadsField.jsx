import { useState } from 'react';

/**
 * Number field for how many market data requests run at once. Saves when the user leaves the
 * field or presses Enter, with the value kept between 0 and `max`.
 * @param {{
 *   value: number,
 *   max: number,
 *   onSave: (threads: number) => void,
 * }} props
 */
export function ThreadsField({ value, max, onSave }) {
  const [draft, setDraft] = useState(null);
  const shown = draft ?? String(value);

  const commit = () => {
    if (draft === null) return;
    const parsed = Number.parseInt(draft, 10);
    const next = Number.isNaN(parsed) ? value : Math.min(Math.max(parsed, 0), max);
    setDraft(null);
    if (next !== value) onSave(next);
  };

  return (
    <div>
      <label htmlFor="threads-input">Requests at once</label>
      <span className="login-field">
        <input
          id="threads-input"
          type="number"
          inputMode="numeric"
          min={0}
          max={max}
          step={1}
          value={shown}
          aria-describedby="threads-hint"
          onChange={(event) => setDraft(event.target.value)}
          onBlur={commit}
          onKeyDown={(event) => {
            if (event.key === 'Enter') commit();
          }}
        />
      </span>
      <small id="threads-hint" className="muted">
        0 means one after another. Up to {max}.
      </small>
    </div>
  );
}

/** @typedef {[string, string]} Option */

/**
 * @param {{
 *   label: string,
 *   value: string,
 *   options: Option[],
 *   onChange: import('react').ChangeEventHandler<HTMLSelectElement>,
 *   disabled?: boolean,
 * }} props
 */
export function Select({ label, value, options, onChange, disabled = false }) {
  return (
    <label>
      {label}
      <span className="login-field">
        <select value={value} onChange={onChange} disabled={disabled}>
          {options.map(([id, text]) => (
            <option key={id} value={id}>
              {text}
            </option>
          ))}
        </select>
      </span>
    </label>
  );
}

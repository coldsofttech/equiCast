import config from '../../../../config/config.js';

/**
 * How many rows every list shows per page.
 *
 * @param {{ value: string,
 *   onChange: import('react').ChangeEventHandler<HTMLSelectElement> }} props
 */
export function PageSizeSelect({ value, onChange }) {
  return (
    <label>
      Page size
      <span className="login-field">
        <select value={value} onChange={onChange}>
          {config.imports.pageSizes.map((size) => (
            <option key={size} value={String(size)}>
              {size}
            </option>
          ))}
        </select>
      </span>
    </label>
  );
}

/**
 * @param {{
 *   label: string,
 *   field: string,
 *   filters: Record<string, string>,
 *   onChange: (field: string, value: string) => void,
 * }} props
 */
export function NumberField({ label, field, filters, onChange }) {
  return (
    <label className="screener-field">
      <span>{label}</span>
      <input
        type="number"
        inputMode="decimal"
        step="any"
        // `field` is always a literal filter name from ScreenerFilters, never user input.
        // eslint-disable-next-line security/detect-object-injection
        value={filters[field]}
        onChange={(event) => onChange(field, event.target.value)}
      />
    </label>
  );
}

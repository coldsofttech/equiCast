/**
 * The box that narrows a list's table.
 * @param {{ value: string, onChange: (value: string) => void }} props
 */
export function TableFilter({ value, onChange }) {
  return (
    <div className="search">
      <input
        type="search"
        aria-label="Filter this watchlist"
        placeholder="Filter by symbol or name"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}

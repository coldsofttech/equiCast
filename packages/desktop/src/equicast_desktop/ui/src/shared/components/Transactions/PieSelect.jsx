/**
 * Where a trade is kept: the account itself or one of its pies.
 * @param {object} props
 * @param {{ id: number, name: string }[]} props.pies
 * @param {number} props.value The pie's id, or 0 for the account.
 * @param {(pieId: number) => void} props.onChange
 */
export function PieSelect({ pies, value, onChange }) {
  return (
    <label>
      <span>
        Pie{' '}
        <span className="required-mark" aria-hidden="true">
          *
        </span>
      </span>
      <span className="login-field">
        <select value={value} onChange={(e) => onChange(Number(e.target.value))}>
          <option value={0}>Account (no pie)</option>
          {pies.map((pie) => (
            <option key={pie.id} value={pie.id}>
              {pie.name}
            </option>
          ))}
        </select>
      </span>
    </label>
  );
}

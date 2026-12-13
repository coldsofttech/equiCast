import { PERIODS } from '../../utils/builtIns.js';

/**
 * What a ranked list measures change over.
 * @param {{ value: string, onChange: (period: string) => void }} props
 */
export function PeriodSwitch({ value, onChange }) {
  return (
    <div className="watchlist-periods" role="group" aria-label="Period">
      {[...PERIODS].map(([period, label]) => (
        <button
          key={period}
          type="button"
          aria-pressed={period === value}
          onClick={() => onChange(period)}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

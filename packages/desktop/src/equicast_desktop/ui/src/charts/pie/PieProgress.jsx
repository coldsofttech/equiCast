import config from '../../config/config.json';
import './PieProgress.css';

const { size: SIZE, stroke: STROKE } = config.charts.pie;
const RADIUS = STROKE / 2;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

/**
 * A small pie that fills clockwise as `value` goes from 0 to `max`; `paused` shows it in the warning color.
 * @param {object} props
 * @param {number} props.value
 * @param {number} props.max
 * @param {string} props.label
 * @param {boolean} [props.paused]
 */
export function PieProgress({ value, max, label, paused = false }) {
  const fraction = max > 0 ? Math.min(Math.max(value / max, 0), 1) : 0;
  return (
    <svg
      className={`pie-progress${paused ? ' pie-progress-paused' : ''}`}
      width={SIZE}
      height={SIZE}
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(fraction * 100)}
    >
      <circle
        className="pie-progress-track"
        cx={SIZE / 2}
        cy={SIZE / 2}
        r={RADIUS}
        strokeWidth={STROKE}
      />
      {/* A stroke as wide as the radius makes the arc a filled slice. */}
      <circle
        className="pie-progress-fill"
        cx={SIZE / 2}
        cy={SIZE / 2}
        r={RADIUS}
        strokeWidth={STROKE}
        strokeDasharray={`${fraction * CIRCUMFERENCE} ${CIRCUMFERENCE}`}
      />
    </svg>
  );
}

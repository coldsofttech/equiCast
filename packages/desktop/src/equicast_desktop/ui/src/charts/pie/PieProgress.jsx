import config from '../../config/config.json';
import './PieProgress.css';

const { size: SIZE, stroke: STROKE } = config.charts.pie;
// A ring as thick, for its width, as the allocation chart's.
const RING = STROKE * 0.24;

/**
 * A pie, small unless given a `size`, that fills clockwise as `value` goes from 0 to `max`; `paused` shows it in the warning color.
 * @param {object} props
 * @param {number} props.value
 * @param {number} props.max
 * @param {string} props.label
 * @param {boolean} [props.paused]
 * @param {number} [props.size] Its width and height on screen.
 * @param {boolean} [props.donut] A ring, leaving the middle free, instead of a filled pie.
 */
export function PieProgress({ value, max, label, paused = false, size = SIZE, donut = false }) {
  const width = donut ? RING : STROKE;
  const radius = donut ? STROKE - RING / 2 : STROKE / 2;
  const circumference = 2 * Math.PI * radius;
  const fraction = max > 0 ? Math.min(Math.max(value / max, 0), 1) : 0;
  return (
    <svg
      className={`pie-progress${paused ? ' pie-progress-paused' : ''}`}
      width={size}
      height={size}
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
        r={radius}
        strokeWidth={width}
      />
      {/* A stroke as wide as the radius makes the arc a filled slice. */}
      <circle
        className="pie-progress-fill"
        cx={SIZE / 2}
        cy={SIZE / 2}
        r={radius}
        strokeWidth={width}
        strokeDasharray={`${fraction * circumference} ${circumference}`}
      />
    </svg>
  );
}

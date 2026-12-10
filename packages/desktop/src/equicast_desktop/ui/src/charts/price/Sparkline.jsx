import { useId } from 'react';
import './Sparkline.css';
import config from '../../config/config.json';

const { width: WIDTH, height: HEIGHT, pad: PAD } = config.charts.sparkline;

/**
 * A small line chart of `values`, oldest first. The first value is the baseline: the line is green
 * where it is above it and red where it is below it.
 *
 * @param {object} props
 * @param {number[] | null | undefined} props.values
 * @param {string} props.label
 */
export function Sparkline({ values, label }) {
  const id = useId();
  if (!values || values.length < 2) {
    // Not looked up yet: a flat dashed line holds the place of the chart.
    return (
      <svg
        className="sparkline"
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        width={WIDTH}
        height={HEIGHT}
        role="img"
        aria-label={`${label} not loaded yet`}
      >
        <line
          className="sparkline-empty"
          x1={PAD}
          y1={HEIGHT / 2}
          x2={WIDTH - PAD}
          y2={HEIGHT / 2}
        />
      </svg>
    );
  }
  const min = Math.min(...values);
  const span = Math.max(...values) - min || 1;
  const step = (WIDTH - 2 * PAD) / (values.length - 1);
  const y = (/** @type {number} */ value) =>
    HEIGHT - PAD - ((value - min) / span) * (HEIGHT - 2 * PAD);
  const points = values
    .map((value, index) => `${(PAD + index * step).toFixed(1)},${y(value).toFixed(1)}`)
    .join(' ');
  const base = y(values[0]);
  return (
    <svg
      className="sparkline"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      width={WIDTH}
      height={HEIGHT}
      role="img"
      aria-label={label}
    >
      <defs>
        <clipPath id={`${id}-above`}>
          <rect x="0" y="0" width={WIDTH} height={base} />
        </clipPath>
        <clipPath id={`${id}-below`}>
          <rect x="0" y={base} width={WIDTH} height={HEIGHT - base} />
        </clipPath>
      </defs>
      <polyline className="sparkline-up" points={points} clipPath={`url(#${id}-above)`} />
      <polyline className="sparkline-down" points={points} clipPath={`url(#${id}-below)`} />
    </svg>
  );
}

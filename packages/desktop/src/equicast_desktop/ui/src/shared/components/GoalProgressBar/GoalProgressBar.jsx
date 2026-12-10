import './GoalProgressBar.css';

/**
 * How much of a goal's target is there, as a bar and a figure. The bar stops at full.
 * @param {{ name: string, percent: number }} props
 */
export function GoalProgressBar({ name, percent }) {
  return (
    <span className="goal-progress">
      <progress
        max={100}
        value={Math.min(Math.max(percent, 0), 100)}
        aria-label={`${name} progress`}
      />
      <span className="goal-progress-figure">{percent.toFixed(1)}%</span>
    </span>
  );
}

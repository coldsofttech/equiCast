import { PieProgress } from '../../../../charts/pie/PieProgress.jsx';

const SIZE = 220;

/**
 * How much of the target is there, as a donut. It stops at full; the figure inside it does not.
 *
 * @param {{ goal: import('../../../../utils/goals.js').Goal, money: (amount: number) => string }} props
 */
export function ProgressPanel({ goal, money }) {
  return (
    <aside className="goal-panel" aria-labelledby="goal-progress-title">
      <h2 id="goal-progress-title" className="section-heading">
        Progress
      </h2>
      <div className="profile-card">
        <div className="goal-panel-chart">
          <PieProgress
            donut
            value={goal.percent}
            max={100}
            size={SIZE}
            label={`${goal.name} progress`}
          />
          <p className="goal-panel-percent">{goal.percent.toFixed(1)}%</p>
        </div>
        <p className="muted">
          {money(goal.current_value)} of {money(goal.target_amount)}
        </p>
      </div>
    </aside>
  );
}

import './GoalStrip.css';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { listGoals } from '../../../api/goals/index.js';
import config from '../../../config/config.json';
import { goalMoney } from '../../../utils/goals.js';
import { GoalIcon } from '../../../shared/components/GoalPurpose/GoalIcon.jsx';
import { GoalProgressBar } from '../GoalProgressBar/GoalProgressBar.jsx';

const { routes } = config.dock;

/**
 * The goals an account or a pie funds, with its share of each. Shows nothing when it funds none.
 * @param {{ accountId?: number, pieId?: number, hidden?: boolean }} props
 */
export function GoalStrip({ accountId, pieId, hidden = false }) {
  const [goals, setGoals] = useState(/** @type {import('../../../utils/goals.js').Goal[]} */ ([]));

  useEffect(() => {
    let current = true;
    listGoals()
      .then((found) => {
        if (current && Array.isArray(found)) setGoals(found);
      })
      // The page is about the account or pie, so it carries on without its goals.
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [accountId, pieId]);

  const funded = goals
    .filter((goal) => goal.status !== 'archived')
    .flatMap((goal) => {
      const source = goal.sources?.find((item) =>
        pieId === undefined ? item.account_id === accountId : item.pie_id === pieId,
      );
      return source ? [{ goal, source }] : [];
    });
  if (funded.length === 0) return null;

  const what = pieId === undefined ? 'account' : 'pie';
  return (
    <section className="goal-strip" aria-label="Goals">
      <ul>
        {funded.map(({ goal, source }) => (
          <li key={goal.id}>
            <Link className="goal-strip-title" to={`${routes.goals}/${goal.id}`}>
              <GoalIcon purpose={goal.purpose} icon={goal.icon} /> <strong>{goal.name}</strong>
            </Link>
            <span className="muted" title={`Share of this ${what}`}>
              {source.share_type === 'percent'
                ? `${source.share_value}%`
                : goalMoney(source.share_value, goal.currency, hidden)}
              <span className="visually-hidden"> of this {what}</span>
            </span>
            <GoalProgressBar name={goal.name} percent={goal.percent} />
            <span className="goal-strip-value">
              <strong>{goalMoney(goal.current_value, goal.currency, hidden)}</strong>
              <span className="muted">
                {' '}
                / {goalMoney(goal.target_amount, goal.currency, hidden)}
              </span>
            </span>
          </li>
        ))}
      </ul>
      {funded.some(({ source }) => source.over_allocated) && (
        <p className="login-error" role="alert">
          Active goals claim more than 100% of this {what}.
        </p>
      )}
    </section>
  );
}

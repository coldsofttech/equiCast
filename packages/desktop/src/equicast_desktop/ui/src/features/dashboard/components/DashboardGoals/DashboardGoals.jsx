import './DashboardGoals.css';
import { Link, useNavigate } from 'react-router-dom';
import config from '../../../../config/config.js';
import { useGoals } from '../../../../hooks/useGoals.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { GoalIcon } from '../../../../shared/components/GoalPurpose/GoalIcon.jsx';
import { GoalProgressBar } from '../../../../shared/components/GoalProgressBar/GoalProgressBar.jsx';
import { GoalPurpose } from '../../../../shared/components/GoalPurpose/GoalPurpose.jsx';
import { goalDate, goalMoney } from '../../../../utils/goals.js';
import { useAccountCount } from '../../hooks/useAccountCount.js';
import { sortGoals } from '../../utils/sortGoals.js';
import { DashboardGoalsSkeleton } from '../DashboardGoalsSkeleton/DashboardGoalsSkeleton.jsx';
import { SectionHeading } from '../SectionHeading/SectionHeading.jsx';

const { routes } = config.dock;

/**
 * The first few active goals, in the order the user chose.
 * @param {{ refreshMinutes?: number, hidden?: boolean, sort?: string }} props
 */
export function DashboardGoals({ refreshMinutes, hidden = false, sort = 'order' }) {
  const navigate = useNavigate();
  const { goals, error } = useGoals(refreshMinutes);
  // As many as the accounts above: more as the window gets wider.
  const dashboardCount = useAccountCount();
  const active = sortGoals(
    (goals ?? []).filter((goal) => goal.status === 'active'),
    sort,
  ).slice(0, dashboardCount);
  const create = () => navigate(routes.goals, { state: { create: true } });

  return (
    <section className="bento-goals" aria-labelledby="goals-title">
      <SectionHeading
        id="goals-title"
        title="Goals"
        to={routes.goals}
        seeAll={active.length > 0 ? { to: routes.goals, label: 'See all goals' } : undefined}
        addLabel="New goal"
        onAdd={active.length > 0 ? create : undefined}
      />
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!goals && !error && <DashboardGoalsSkeleton count={dashboardCount} />}
      {goals && active.length === 0 && (
        <EmptyState
          title="No active goals"
          description="Set a goal and map accounts or pies to it to track progress toward it."
          action="Set a goal"
          onAction={create}
        />
      )}
      {active.length > 0 && (
        <ul className="dashboard-goals">
          {active.map((goal) => (
            <li key={goal.id}>
              <Link className="dashboard-goals-title" to={`${routes.goals}/${goal.id}`}>
                <GoalIcon purpose={goal.purpose} icon={goal.icon} /> <strong>{goal.name}</strong>
              </Link>
              <GoalPurpose goal={goal} />
              <GoalProgressBar name={goal.name} percent={goal.percent} />
              <div className="dashboard-goals-footer">
                <p className="muted">{goalDate(goal.target_date)}</p>
                <p>{goalMoney(goal.current_value, goal.currency, hidden)}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

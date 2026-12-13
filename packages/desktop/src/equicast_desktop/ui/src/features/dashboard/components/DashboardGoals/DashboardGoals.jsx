import './DashboardGoals.css';
import { Link, useNavigate } from 'react-router-dom';
import config from '../../../../config/config.json';
import { useGoals } from '../../../../hooks/useGoals.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { GoalIcon } from '../../../../shared/components/GoalPurpose/GoalIcon.jsx';
import { GoalProgressBar } from '../../../../shared/components/GoalProgressBar/GoalProgressBar.jsx';
import { GoalPurpose } from '../../../../shared/components/GoalPurpose/GoalPurpose.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { goalDate, goalMoney } from '../../../../utils/goals.js';
import { SectionHeading } from '../SectionHeading/SectionHeading.jsx';

const { routes } = config.dock;
const { dashboardCount } = config.goals;

/**
 * The first few active goals, in the user's order.
 * @param {{ refreshMinutes?: number, hidden?: boolean }} props
 */
export function DashboardGoals({ refreshMinutes, hidden = false }) {
  const navigate = useNavigate();
  const { goals, error } = useGoals(refreshMinutes);
  const active = (goals ?? []).filter((goal) => goal.status === 'active').slice(0, dashboardCount);
  const create = () => navigate(routes.goals, { state: { create: true } });

  return (
    <section aria-labelledby="goals-title">
      <SectionHeading
        id="goals-title"
        title="Goals"
        to={routes.goals}
        seeAll={active.length > 0 ? { to: routes.goals, label: 'See all goals' } : undefined}
        addLabel="New goal"
        onAdd={create}
      />
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!goals && !error && <PageLoading label="Loading goals…" />}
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

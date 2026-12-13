import './GoalDetail.css';
import { useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { setGoalSources, updateGoal } from '../../../../api/goals/index.js';
import config from '../../../../config/config.json';
import { useGoals } from '../../../../hooks/useGoals.js';
import { CompactBar } from '../../../../shared/components/CompactBar/CompactBar.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { GoalIcon } from '../../../../shared/components/GoalPurpose/GoalIcon.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { SummaryStrip } from '../../../../shared/components/SummaryStrip/SummaryStrip.jsx';
import '../../../../styles/highlights.css';
import {
  STATUS_LABELS,
  daysText,
  goalDate,
  goalMoney,
  purposeLabel,
} from '../../../../utils/goals.js';
import { GoalActions } from '../../components/GoalActions/GoalActions.jsx';
import { GoalForm } from '../../components/GoalForm/GoalForm.jsx';
import { ProgressPanel } from './ProgressPanel.jsx';
import { SourceList } from './SourceList.jsx';

const { routes } = config.dock;

/** @param {{ user: { live_refresh_minutes?: number }, balancesHidden?: boolean }} props */
export function GoalDetail({ user, balancesHidden = false }) {
  const { goalId } = useParams();
  const navigate = useNavigate();
  // Every goal, so that the form can warn of shares claimed elsewhere.
  const { goals, error, reload } = useGoals(user.live_refresh_minutes);
  const [editing, setEditing] = useState(false);
  const headingRef = useRef(null);
  const goal = goals?.find((item) => String(item.id) === goalId);

  if (!goal) {
    if (!goals && !error) return <PageLoading label="Loading goal…" />;
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {error || 'Goal not found.'}
        </p>
        <Link to={routes.goals}>Back to goals</Link>
      </section>
    );
  }
  const money = (/** @type {number} */ amount) => goalMoney(amount, goal.currency, balancesHidden);
  const figures = [
    { label: 'Current value', value: money(goal.current_value) },
    { label: 'Target', value: money(goal.target_amount) },
    goal.over > 0
      ? { label: 'Over target', value: money(goal.over) }
      : { label: 'Remaining', value: money(goal.remaining) },
    { label: 'Target date', value: goalDate(goal.target_date) },
  ];
  const count = goal.sources.length;

  return (
    <section className="profile" aria-labelledby="goal-title">
      <CompactBar
        headingRef={headingRef}
        name={goal.name}
        icon={<GoalIcon purpose={goal.purpose} icon={goal.icon} size={28} />}
      >
        <strong>{money(goal.current_value)}</strong>{' '}
        <span className="muted">{goal.percent.toFixed(1)}%</span>
      </CompactBar>
      <div className="page-heading">
        <div className="account-card-summary">
          <span className="goal-icon">
            <GoalIcon purpose={goal.purpose} icon={goal.icon} size={56} />
          </span>
          <div>
            <h2 className="eyebrow">Goal</h2>
            {/* The bar follows the title: a short page cannot scroll the whole heading away. */}
            <h1 id="goal-title" className="page-title" ref={headingRef}>
              {goal.name}
            </h1>
            <div className="goal-badges">
              <span className="chip">{purposeLabel(goal)}</span>
              <span className="chip">{STATUS_LABELS[goal.status]}</span>
            </div>
            {goal.description && <p className="muted">{goal.description}</p>}
          </div>
        </div>
        <GoalActions
          goal={goal}
          onEdit={() => setEditing(true)}
          onChanged={reload}
          onDeleted={() => navigate(routes.goals, { replace: true })}
        />
      </div>

      <SummaryStrip compact items={figures} />
      <ul className="pie-highlights muted" aria-label="Goal highlights">
        <li>
          <strong>{count}</strong> funding {count === 1 ? 'source' : 'sources'}
        </li>
        {goal.days_left !== null && (
          <li>
            {goal.days_left < 0 ? 'Target date passed' : 'Days left'}{' '}
            <strong>{daysText(goal.days_left)}</strong>
          </li>
        )}
        {goal.unpriced_count > 0 && <li>Some holdings have no price yet and count at cost</li>}
      </ul>

      <div className="goal-layout">
        <SourceList goal={goal} money={money} />
        <ProgressPanel goal={goal} money={money} />
      </div>

      <Spotlight open={editing} label="Edit goal" onClose={() => setEditing(false)}>
        <div className="spotlight-confirm">
          <h2>Edit goal</h2>
          <GoalForm
            initial={goal}
            goals={goals ?? []}
            submitLabel="Save changes"
            onSubmit={async (details, sources) => {
              await updateGoal(goal.id, details);
              await setGoalSources(goal.id, sources);
              setEditing(false);
              reload();
            }}
          />
        </div>
      </Spotlight>
    </section>
  );
}

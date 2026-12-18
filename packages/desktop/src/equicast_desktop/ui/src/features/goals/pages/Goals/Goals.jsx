import './Goals.css';
import { useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { createGoal, reorderGoals } from '../../../../api/goals/index.js';
import config from '../../../../config/config.js';
import { useDragOrder } from '../../../../hooks/useDragOrder.js';
import { useGoals } from '../../../../hooks/useGoals.js';
import { CompactBar } from '../../../../shared/components/CompactBar/CompactBar.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { GoalListSkeleton } from '../../components/GoalListSkeleton/GoalListSkeleton.jsx';
import { GoalFilters } from '../../components/GoalFilters/GoalFilters.jsx';
import { GoalForm } from '../../components/GoalForm/GoalForm.jsx';
import { GoalTable } from '../../components/GoalList/GoalTable.jsx';
import {
  MY_ORDER,
  NO_FILTERS,
  fundingOptions,
  mergeOrder,
  nextSort,
  visibleGoals,
} from '../../utils/view.js';

const { routes } = config.dock;

/** @param {{ user: { live_refresh_minutes?: number }, balancesHidden?: boolean }} props */
export function Goals({ user, balancesHidden = false }) {
  const { goals, error, reload } = useGoals(user.live_refresh_minutes);
  const navigate = useNavigate();
  const { state } = useLocation();
  const [adding, setAdding] = useState(Boolean(state?.create));
  const [failure, setFailure] = useState('');
  const [filters, setFilters] = useState(NO_FILTERS);
  const [sort, setSort] = useState(MY_ORDER);
  const headingRef = useRef(null);

  const shown = goals ? visibleGoals(goals, filters, sort) : [];
  const order = useDragOrder(
    shown,
    (goal) => goal.id,
    (ids) =>
      reorderGoals(
        mergeOrder(
          (goals ?? []).map((goal) => goal.id),
          ids,
        ),
      ).then(reload),
    setFailure,
    (goal) => goal.name,
  );
  // Dragging only makes sense in the user's own order.
  const mine = sort.key === MY_ORDER.key;
  // Achieved and archived goals are left out until asked for, so say how many are.
  const closed =
    goals && !filters.showClosed && !filters.status
      ? goals.filter((goal) => goal.status !== 'active').length
      : 0;

  const loading = !goals && !error;

  return (
    <section className="goals-page" aria-labelledby="goals-page-title">
      <CompactBar headingRef={headingRef} name="Your goals">
        {goals && (
          <span className="muted">
            {goals.length} {goals.length === 1 ? 'goal' : 'goals'}
          </span>
        )}
      </CompactBar>
      <div ref={headingRef}>
        <h2 id="goals-page-title" className="eyebrow">
          Goals
        </h2>
        <div className="page-heading">
          <h1 className="page-title">Your goals</h1>
          <button type="button" className="button-primary" onClick={() => setAdding(true)}>
            Create goal
          </button>
        </div>
      </div>
      <p className="muted">Save towards targets funded by your accounts and pies.</p>

      {(error || failure) && (
        <p className="login-error" role="alert">
          {error || failure}
        </p>
      )}
      {loading && <GoalListSkeleton />}
      {goals && goals.length === 0 && (
        <EmptyState
          title="No goals yet"
          description="Create a goal and fund it with accounts or pies to track progress toward it."
        />
      )}
      {goals && goals.length > 0 && (
        <>
          {/* Above both panes, so that the filters and the table start level. */}
          <div className="goals-results-head">
            <p className="muted" aria-live="polite">
              {shown.length} of {goals.length} {goals.length === 1 ? 'goal' : 'goals'}
              {closed > 0 && ` (${closed} achieved or archived hidden)`}
            </p>
            {!mine && (
              <button type="button" className="filter-clear" onClick={() => setSort(MY_ORDER)}>
                Back to my order
              </button>
            )}
          </div>
          <div className="filter-layout">
            <GoalFilters
              filters={filters}
              funding={fundingOptions(goals)}
              onChange={(changes) => setFilters((current) => ({ ...current, ...changes }))}
              onReset={() => setFilters(NO_FILTERS)}
            />
            <div className="goals-results">
              {shown.length === 0 ? (
                <p className="muted">No goals match.</p>
              ) : (
                <GoalTable
                  goals={order.ordered}
                  hidden={balancesHidden}
                  sort={sort}
                  onSort={(key) => setSort((current) => nextSort(current, key))}
                  order={mine ? order : null}
                />
              )}
              <p className="visually-hidden" aria-live="polite">
                {order.announcement}
              </p>
            </div>
          </div>
        </>
      )}
      <Spotlight open={adding} label="Create goal" onClose={() => setAdding(false)}>
        <div className="spotlight-confirm">
          <h2>Create goal</h2>
          <GoalForm
            goals={goals ?? []}
            submitLabel="Create goal"
            onSubmit={async (details, sources) => {
              const goal = await createGoal({ ...details, sources });
              navigate(`${routes.goals}/${goal.id}`);
            }}
          />
        </div>
      </Spotlight>
    </section>
  );
}

import config from '../../../../config/config.js';
import { Select } from '../Select/Select.jsx';

// JSON arrays are typed string[][], so the pairs are asserted here.
const ACCOUNT_SORTS = /** @type {[string, string][]} */ (config.dashboard.accountSorts);
const GOAL_SORTS = /** @type {[string, string][]} */ (config.dashboard.goalSorts);

/**
 * The Dashboard card: how the accounts and goals on the Dashboard are ranked.
 * @param {{ accountSort: string, goalSort: string,
 *   onAccountSort: import('react').ChangeEventHandler<HTMLSelectElement>,
 *   onGoalSort: import('react').ChangeEventHandler<HTMLSelectElement> }} props
 */
export function DashboardCard({ accountSort, goalSort, onAccountSort, onGoalSort }) {
  return (
    <div className="profile-card" role="group" aria-labelledby="dashboard-settings-title">
      <h3 id="dashboard-settings-title" className="settings-danger-title">
        Dashboard
      </h3>
      <Select
        label="Show accounts by"
        value={accountSort}
        options={ACCOUNT_SORTS}
        onChange={onAccountSort}
      />
      <Select label="Show goals by" value={goalSort} options={GOAL_SORTS} onChange={onGoalSort} />
    </div>
  );
}

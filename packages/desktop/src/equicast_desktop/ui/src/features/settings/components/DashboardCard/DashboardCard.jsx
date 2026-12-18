import config from '../../../../config/config.js';
import { Select } from '../Select/Select.jsx';

// JSON arrays are typed string[][], so the pairs are asserted here.
const SORTS = /** @type {[string, string][]} */ (config.dashboard.accountSorts);

/**
 * The Dashboard card: how the accounts on the Dashboard are ranked.
 * @param {{ accountSort: string,
 *   onChange: import('react').ChangeEventHandler<HTMLSelectElement> }} props
 */
export function DashboardCard({ accountSort, onChange }) {
  return (
    <div className="profile-card" role="group" aria-labelledby="dashboard-settings-title">
      <h3 id="dashboard-settings-title" className="settings-danger-title">
        Dashboard
      </h3>
      <Select label="Show accounts by" value={accountSort} options={SORTS} onChange={onChange} />
    </div>
  );
}

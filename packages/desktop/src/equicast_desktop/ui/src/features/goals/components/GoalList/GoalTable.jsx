import '../../../../styles/watchlistTable.css';
import './GoalList.css';
import { Link } from 'react-router-dom';
import config from '../../../../config/config.json';
import { DragHandle } from '../../../../shared/components/DragHandle/DragHandle.jsx';
import { GoalIcon } from '../../../../shared/components/GoalPurpose/GoalIcon.jsx';
import { GoalProgressBar } from '../../../../shared/components/GoalProgressBar/GoalProgressBar.jsx';
import { GoalPurpose } from '../../../../shared/components/GoalPurpose/GoalPurpose.jsx';
import { SortHead } from '../../../../shared/components/SortHead/SortHead.jsx';
import { STATUS_LABELS, goalDate, goalMoney } from '../../../../utils/goals.js';

const { routes } = config.dock;

/**
 * The goals as a table, sorted by its column headers.
 *
 * @param {object} props
 * @param {import('../../../../utils/goals.js').Goal[]} props.goals
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {import('../../utils/view.js').GoalSort} props.sort
 * @param {(key: string) => void} props.onSort
 * @param {ReturnType<typeof import('../../../../hooks/useDragOrder.js').useDragOrder> | null} props.order
 */
export function GoalTable({ goals, hidden, sort, onSort, order }) {
  /** @param {string} id @param {string} label */
  const head = (id, label) => (
    <SortHead id={id} sort={sort} onSort={onSort}>
      {label}
    </SortHead>
  );
  return (
    <div className="watchlist-table-wrap">
      <table className="watchlist-table goal-table">
        <thead>
          <tr>
            {order && (
              <th scope="col" className="goal-order">
                <span className="visually-hidden">Order</span>
              </th>
            )}
            {head('name', 'Goal')}
            {head('purpose', 'Purpose')}
            <th scope="col">Funded by</th>
            {head('progress', 'Progress')}
            {head('target_amount', 'Current / target')}
            {head('target_date', 'Target date')}
            {head('status', 'Status')}
          </tr>
        </thead>
        <tbody>
          {goals.map((goal) => (
            <tr key={goal.id} {...order?.rowProps(goal.id)}>
              {order && (
                <td>
                  <DragHandle name={goal.name} {...order.handleProps(goal.id)} />
                </td>
              )}
              <td>
                <Link
                  className="watchlist-link"
                  to={`${routes.goals}/${goal.id}`}
                  draggable={false}
                >
                  <GoalIcon purpose={goal.purpose} icon={goal.icon} />
                  <strong>{goal.name}</strong>
                </Link>
              </td>
              <td>
                <GoalPurpose goal={goal} />
              </td>
              <td>{goal.sources.map((source) => source.name).join(', ') || '—'}</td>
              <td>
                <GoalProgressBar name={goal.name} percent={goal.percent} />
              </td>
              <td>
                {goalMoney(goal.current_value, goal.currency, hidden)} /{' '}
                {goalMoney(goal.target_amount, goal.currency, hidden)}
              </td>
              <td>{goalDate(goal.target_date)}</td>
              <td>{STATUS_LABELS[goal.status]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

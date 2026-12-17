import { Link } from 'react-router-dom';
import { changeText } from '../../../../utils/format.js';
import { isSlimCards } from '../../../../utils/cardStyle.js';
import { profitClass } from '../../../../utils/profit.js';
import { Icon } from '../../../../icons/Icon.jsx';
import { awaitsPrice } from '../../utils/sortHoldings.js';

const HIDDEN = '••••••';

/**
 * One pie of an account as a card: its name, holdings count, value and return. Shown as a single
 * slim row when the user chose the slim holding card style.
 *
 * @param {object} props
 * @param {number} props.accountId
 * @param {any} props.pie
 * @param {(value: number) => string} props.money
 * @param {boolean} props.balancesHidden
 */
export function PieCard({ accountId, pie, money, balancesHidden }) {
  const slim = isSlimCards();
  const count = pie.holdings.length === 1 ? '1 holding' : `${pie.holdings.length} holdings`;
  const link = (
    <Link className="holding-link" to={`/accounts/${accountId}/pies/${pie.id}`} state={{ pie }}>
      <strong>{pie.name}</strong>
    </Link>
  );
  const value = <strong>{balancesHidden ? HIDDEN : money(pie.value)}</strong>;
  const change = (
    <span className={profitClass(pie.profit, 'muted')}>
      {balancesHidden
        ? '••••'
        : pie.holdings.some(awaitsPrice)
          ? 'Loading…'
          : changeText(money, pie.profit, pie.profit_pct)}
    </span>
  );
  if (slim) {
    return (
      <li className="profile-card holding-slim" title={pie.description || undefined}>
        <span className="instrument-name holding-slim-name">
          <Icon name={pie.icon} />
          {link}
        </span>
        <span className="muted holding-slim-count" title={count}>
          {pie.holdings.length}
        </span>
        <span className="holding-slim-value">{value}</span>
        <span className="holding-slim-change">{change}</span>
      </li>
    );
  }
  return (
    <li className="profile-card holding-item holding-position" title={pie.description || undefined}>
      <span className="holding-main">
        <span className="instrument-name">
          <Icon name={pie.icon} />
          {link}
        </span>
        <span className="muted">{count}</span>
      </span>
      <span className="holding-figures">
        {value}
        {change}
      </span>
    </li>
  );
}

import { BsPieChart, BsWallet2 } from 'react-icons/bs';
import { Link } from 'react-router-dom';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { sourcePath } from '../../../../utils/goals.js';

/**
 * A card for each account and pie funding the goal: its share and what it adds.
 *
 * @param {{ goal: import('../../../../utils/goals.js').Goal, money: (amount: number) => string }} props
 */
export function SourceList({ goal, money }) {
  const over = goal.sources.filter((source) => source.over_allocated);
  return (
    <section aria-labelledby="goal-sources-title">
      <h2 id="goal-sources-title" className="section-heading">
        Funded by
      </h2>
      {over.length > 0 && (
        <p className="login-error" role="alert">
          Active goals claim more than 100% of: {over.map((source) => source.name).join(', ')}.
        </p>
      )}
      {goal.sources.length === 0 ? (
        <div className="profile-card">
          <EmptyState
            title="Nothing funds this goal yet"
            description="Edit it to choose accounts or pies."
          />
        </div>
      ) : (
        <ul className="holding-list goal-sources">
          {goal.sources.map((source) => {
            const pie = source.pie_id !== null;
            const Glyph = pie ? BsPieChart : BsWallet2;
            const share =
              source.share_type === 'percent'
                ? `${source.share_value}%`
                : money(source.share_value);
            return (
              <li key={sourcePath(source)} className="profile-card holding-item goal-source">
                <span className="holding-main">
                  <span className="instrument-name">
                    <Glyph aria-hidden="true" />
                    <Link className="account-card-link" to={sourcePath(source)}>
                      <strong>{source.name}</strong>
                    </Link>
                    <span className="chip">{pie ? 'Pie' : 'Account'}</span>
                  </span>
                  <span className="muted">
                    {share} of this {pie ? 'pie' : 'account'}
                  </span>
                </span>
                <span className="holding-figures">
                  <strong>{money(source.value)}</strong>
                  <span className="muted">
                    {((source.value / goal.target_amount) * 100).toFixed(1)}% of target
                  </span>
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

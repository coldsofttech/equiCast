import './SourcePicker.css';
import { sourceKey } from '../../utils/sources.js';
import { SourceRow } from './SourceRow.jsx';

/**
 * Picks the accounts and pies that fund a goal. A pie is already part of its account, so only one
 * of the two can be ticked.
 *
 * @param {object} props
 * @param {import('../../hooks/useSourceOptions.js').SourceAccount[]} props.accounts
 * @param {Record<string, import('../../utils/sources.js').Share>} props.selection
 * @param {(selection: Record<string, import('../../utils/sources.js').Share>) => void} props.onChange
 * @param {import('../../../../utils/goals.js').Goal[]} props.goals
 * @param {number} [props.goalId]
 */
export function SourcePicker({ accounts, selection, onChange, goals, goalId }) {
  const picked = new Map(Object.entries(selection));
  const change = (
    /** @type {string} */ key,
    /** @type {import('../../utils/sources.js').Share | null} */ share,
  ) => {
    const next = new Map(picked);
    if (share) next.set(key, share);
    else next.delete(key);
    onChange(Object.fromEntries(next));
  };
  const row = { goals, goalId, onChange: change };

  return (
    <fieldset className="source-picker">
      <legend>Funded by</legend>
      {accounts.length === 0 && <p className="muted">Create an account to fund this goal.</p>}
      <ul>
        {accounts.map((account) => {
          const key = sourceKey('account', account.id);
          const pieKeys = account.pies.map((pie) => sourceKey('pie', pie.id));
          return [
            <SourceRow
              key={key}
              {...row}
              sourceKey={key}
              name={account.name}
              share={picked.get(key)}
              disabled={pieKeys.some((pie) => picked.has(pie))}
            />,
            ...account.pies.map((pie) => {
              const pieKey = sourceKey('pie', pie.id);
              return (
                <SourceRow
                  key={pieKey}
                  {...row}
                  nested
                  sourceKey={pieKey}
                  name={pie.name}
                  share={picked.get(pieKey)}
                  disabled={picked.has(key)}
                />
              );
            }),
          ];
        })}
      </ul>
    </fieldset>
  );
}

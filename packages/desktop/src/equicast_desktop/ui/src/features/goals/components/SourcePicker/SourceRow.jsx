import { claimedElsewhere } from '../../utils/sources.js';
import { Segmented } from '../Segmented/Segmented.jsx';

/**
 * One account or pie, with how much of it funds the goal once ticked.
 *
 * @param {object} props
 * @param {string} props.sourceKey
 * @param {string} props.name
 * @param {boolean} [props.nested] Whether it is a pie under its account.
 * @param {boolean} [props.disabled]
 * @param {import('../../utils/sources.js').Share} [props.share]
 * @param {import('../../../../utils/goals.js').Goal[]} props.goals
 * @param {number} [props.goalId]
 * @param {(key: string, share: import('../../utils/sources.js').Share | null) => void} props.onChange
 */
export function SourceRow({ sourceKey, name, nested, disabled, share, goals, goalId, onChange }) {
  const claimed = claimedElsewhere(goals, sourceKey, goalId);
  const over = share?.share_type === 'percent' && claimed + Number(share.share_value) > 100;
  return (
    <li className={nested ? 'source-row source-row-nested' : 'source-row'}>
      <label className="source-name">
        <input
          type="checkbox"
          checked={Boolean(share)}
          disabled={disabled}
          onChange={(event) =>
            onChange(
              sourceKey,
              event.target.checked ? { share_type: 'percent', share_value: '100' } : null,
            )
          }
        />
        {name}
      </label>
      {share && (
        <span className="source-share">
          <Segmented
            label={`Share type for ${name}`}
            value={share.share_type}
            options={[
              ['percent', 'Percent'],
              ['amount', 'Amount'],
            ]}
            onChange={(type) =>
              onChange(sourceKey, {
                ...share,
                share_type: /** @type {'percent' | 'amount'} */ (type),
              })
            }
          />
          <span className="login-field">
            <input
              type="number"
              required
              min="0.01"
              max={share.share_type === 'percent' ? 100 : undefined}
              step="any"
              aria-label={`Share of ${name}`}
              value={share.share_value}
              onChange={(event) =>
                onChange(sourceKey, { ...share, share_value: event.target.value })
              }
            />
          </span>
        </span>
      )}
      {over && (
        <p className="source-warning" role="status">
          Other goals already claim {claimed}% of {name}.
        </p>
      )}
    </li>
  );
}

import { useState } from 'react';
import {
  BsArchive,
  BsArrowCounterclockwise,
  BsBoxArrowUp,
  BsPencil,
  BsTrash,
} from 'react-icons/bs';
import { deleteGoal, reopenGoal, setGoalArchived } from '../../../../api/goals/index.js';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';

/**
 * What can be done with a goal: edit, archive, reopen once achieved, and delete after asking.
 *
 * @param {object} props
 * @param {import('../../../../utils/goals.js').Goal} props.goal
 * @param {() => void} props.onEdit
 * @param {() => void} props.onChanged
 * @param {() => void} props.onDeleted
 */
export function GoalActions({ goal, onEdit, onChanged, onDeleted }) {
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState('');
  const archived = goal.status === 'archived';
  const run = (/** @type {Promise<unknown>} */ change, done = onChanged) => {
    setError('');
    change.then(done).catch((err) => setError(err instanceof Error ? err.message : String(err)));
  };

  /** @param {string} label @param {import('react-icons').IconType} Glyph @param {() => void} onClick */
  const button = (label, Glyph, onClick, extra = '') => (
    <button
      type="button"
      className={`icon-button${extra}`}
      aria-label={label}
      title={label}
      onClick={onClick}
    >
      <Glyph aria-hidden="true" />
    </button>
  );

  return (
    <div className="account-actions">
      {goal.status === 'achieved' &&
        button('Reopen', BsArrowCounterclockwise, () => run(reopenGoal(goal.id)))}
      {button(archived ? 'Unarchive' : 'Archive', archived ? BsBoxArrowUp : BsArchive, () =>
        run(setGoalArchived(goal.id, !archived)),
      )}
      {button('Delete', BsTrash, () => setConfirming(true), ' icon-button-danger')}
      {button('Edit', BsPencil, onEdit)}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <Spotlight open={confirming} label="Delete goal" onClose={() => setConfirming(false)}>
        <div className="spotlight-confirm">
          <h2>Delete goal</h2>
          <p>
            This will permanently delete <strong>{goal.name}</strong>. Its accounts and pies are not
            touched.
          </p>
          <div className="profile-actions">
            <button
              type="button"
              className="settings-delete"
              onClick={() => {
                setConfirming(false);
                run(deleteGoal(goal.id), onDeleted);
              }}
            >
              Delete goal
            </button>
            <button
              type="button"
              className="button-outline"
              data-autofocus
              onClick={() => setConfirming(false)}
            >
              Cancel
            </button>
          </div>
        </div>
      </Spotlight>
    </div>
  );
}

import { useEffect, useState } from 'react';
import { listGoals, setGoalSources, updateGoal } from '../../../../api/goals/index.js';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { GoalForm } from '../GoalForm/GoalForm.jsx';

/**
 * The Edit goal dialog. Every goal is read only once it opens, so that the form can warn of shares
 * claimed elsewhere.
 *
 * @param {object} props
 * @param {import('../../../../utils/goals.js').Goal} props.goal
 * @param {boolean} props.open
 * @param {() => void} props.onClose
 * @param {() => void} props.onSaved Called once the goal and its sources are saved.
 */
export function GoalEditor({ goal, open, onClose, onSaved }) {
  const [goals, setGoals] = useState(
    /** @type {import('../../../../utils/goals.js').Goal[]} */ ([]),
  );

  useEffect(() => {
    if (!open) return undefined;
    let current = true;
    listGoals()
      .then((found) => {
        if (current && Array.isArray(found)) setGoals(found);
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [open]);

  return (
    <Spotlight open={open} label="Edit goal" onClose={onClose}>
      <div className="spotlight-confirm">
        <h2>Edit goal</h2>
        <GoalForm
          initial={goal}
          goals={goals}
          submitLabel="Save changes"
          onSubmit={async (details, sources) => {
            await updateGoal(goal.id, details);
            await setGoalSources(goal.id, sources);
            onSaved();
          }}
        />
      </div>
    </Spotlight>
  );
}

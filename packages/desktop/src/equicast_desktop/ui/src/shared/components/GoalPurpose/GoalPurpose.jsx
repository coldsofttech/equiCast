import './GoalPurpose.css';
import { purposeLabel } from '../../../utils/goals.js';
import { GoalIcon } from './GoalIcon.jsx';

/** A goal's purpose as an icon and its name. @param {{ goal: { purpose: string, custom_purpose?: string } }} props */
export function GoalPurpose({ goal }) {
  return (
    <span className="chip goal-purpose">
      <GoalIcon purpose={goal.purpose} />
      {purposeLabel(goal)}
    </span>
  );
}

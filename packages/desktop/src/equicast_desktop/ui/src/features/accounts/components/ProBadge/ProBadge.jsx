import { BsLockFill, BsUnlockFill } from 'react-icons/bs';
import { useLicenseType } from '../../../../hooks/useLicenseType.js';
import './ProBadge.css';

const TRIAL_HINT = 'Pro, included in your trial';

/**
 * Marks a part of Pro: closed lock when locked, open lock during a trial, nothing with Pro.
 * @param {object} props
 * @param {boolean} [props.locked] The part is not available.
 * @param {boolean} [props.compact] Only the icon, for small chips during a trial.
 */
export function ProBadge({ locked = false, compact = false }) {
  const trial = useLicenseType() === 'trial';
  if (!locked && !trial) return null;
  if (!locked && compact) {
    return (
      <span
        className="pro-badge pro-badge--icon"
        role="img"
        aria-label={TRIAL_HINT}
        title={TRIAL_HINT}
      >
        <BsUnlockFill aria-hidden="true" />
      </span>
    );
  }
  const Lock = locked ? BsLockFill : BsUnlockFill;
  return (
    <span className="pro-badge">
      <Lock aria-hidden="true" /> Pro
    </span>
  );
}

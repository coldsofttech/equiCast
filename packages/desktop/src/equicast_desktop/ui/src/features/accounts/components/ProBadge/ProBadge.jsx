import { BsLockFill } from 'react-icons/bs';
import './ProBadge.css';

/** Marks something as part of Pro. */
export function ProBadge() {
  return (
    <span className="pro-badge">
      <BsLockFill aria-hidden="true" /> Pro
    </span>
  );
}

import './LockedControls.css';
import { ProBadge } from '../ProBadge/ProBadge.jsx';

const OPTIONS = [
  'Colour by risk level',
  'Colour by concentration',
  'Day, month or year return',
  'Group by sector or industry',
  'Expand Other',
  'Export image',
];

/** The Pro heatmap options, shown locked. */
export function LockedControls() {
  return (
    <div className="heatmap-locked" role="group" aria-label="Pro heatmap options">
      <ProBadge locked />
      {OPTIONS.map((option) => (
        <button key={option} type="button" className="heatmap-locked__option" disabled>
          {option}
        </button>
      ))}
    </div>
  );
}

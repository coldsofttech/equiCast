import config from '../../../../config/config.js';
import { Select } from '../Select/Select.jsx';

// JSON arrays are typed string[][], so the pairs are asserted here.
const CARD_STYLES = /** @type {[string, string][]} */ (config.settings.holdingCardStyles);

/**
 * The Display card: how holding and pie cards are shown.
 * @param {{ holdingCardStyle: string,
 *   onChange: import('react').ChangeEventHandler<HTMLSelectElement> }} props
 */
export function DisplayCard({ holdingCardStyle, onChange }) {
  return (
    <div className="profile-card" role="group" aria-labelledby="display-title">
      <h3 id="display-title" className="settings-danger-title">
        Display
      </h3>
      <Select
        label="Holding card style"
        value={holdingCardStyle}
        options={CARD_STYLES}
        onChange={onChange}
      />
    </div>
  );
}

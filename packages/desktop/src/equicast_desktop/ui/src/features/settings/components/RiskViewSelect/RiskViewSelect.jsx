import { useEffect, useState } from 'react';
import config from '../../../../config/config.json';
import { getLicense } from '../../../../api/license/index.js';

/**
 * How the risk of a pie or account is shown. Composition can only be chosen with Pro.
 *
 * @param {{ value: string,
 *   onChange: import('react').ChangeEventHandler<HTMLSelectElement> }} props
 */
export function RiskViewSelect({ value, onChange }) {
  const [unlocked, setUnlocked] = useState(false);

  useEffect(() => {
    let current = true;
    getLicense()
      .then((license) => {
        if (!current) return;
        setUnlocked(
          license.features.some(
            (/** @type {{ id: string, unlocked: boolean }} */ feature) =>
              feature.id === 'risk' && feature.unlocked,
          ),
        );
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, []);

  return (
    <label>
      Pie and account risk
      <span className="login-field">
        <select value={value} onChange={onChange}>
          {config.settings.riskViews.map(([id, text]) => (
            <option key={id} value={id} disabled={id === 'composition' && !unlocked}>
              {id === 'composition' && !unlocked ? `${text} (Pro)` : text}
            </option>
          ))}
        </select>
      </span>
    </label>
  );
}

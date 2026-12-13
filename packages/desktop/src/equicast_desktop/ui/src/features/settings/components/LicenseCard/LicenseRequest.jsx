import { useState } from 'react';
import { requestLicense } from '../../../../api/license/index.js';
import { LicensePlanSummary } from './LicensePlanSummary.jsx';

/**
 * Generates this computer's device ID and says who to send it to for a key.
 * @param {object} props
 * @param {{id: string, name: string}[]} props.types The license types that can be asked for.
 * @param {() => void} props.onShowPlans Opens the comparison of the plans.
 */
export function LicenseRequest({ types, onShowPlans }) {
  const [chosen, setType] = useState('');
  const type = chosen || types[0]?.id;
  const [result, setResult] = useState(null);
  const [status, setStatus] = useState('');

  async function generate() {
    setStatus('');
    try {
      setResult(await requestLicense(type));
    } catch (err) {
      setStatus(err instanceof Error ? err.message : String(err));
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(result.message);
      setStatus('Copied');
    } catch {
      setStatus('Could not copy. Select the device ID and copy it yourself.');
    }
  }

  return (
    <div className="license-request">
      <p className="muted">Choose a type and generate the ID of this computer.</p>
      <div className="license-request__row">
        <fieldset className="license-types">
          <legend className="visually-hidden">License type</legend>
          {types.map(({ id: value, name }) => (
            <label key={value}>
              <input
                type="radio"
                className="visually-hidden"
                name="license-type"
                checked={type === value}
                onChange={() => {
                  setType(value);
                  setResult(null);
                }}
              />
              {name}
            </label>
          ))}
        </fieldset>
        <button type="button" className="profile-button" onClick={generate}>
          Generate device ID
        </button>
      </div>
      <LicensePlanSummary type={type} onShowMore={onShowPlans} />
      {result && (
        <div className="license-result">
          <code className="license-device">{result.device_hash}</code>
          <p>
            Email <strong>{result.email}</strong> with the subject “{result.subject}” and this ID.
            The key you get back works on this computer only.
          </p>
          <button type="button" className="profile-button" onClick={copy}>
            Copy request
          </button>
        </div>
      )}
      <p className="muted license-status" role="status">
        {status}
      </p>
    </div>
  );
}

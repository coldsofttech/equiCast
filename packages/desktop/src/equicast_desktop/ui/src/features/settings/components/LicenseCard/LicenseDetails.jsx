import { useState } from 'react';

/**
 * What each installed feature is worth under the license, and removing the license.
 * @param {object} props
 * @param {object} props.license The license status from the API.
 * @param {boolean} props.busy
 * @param {() => Promise<boolean>} props.onRemove
 */
export function LicenseDetails({ license, busy, onRemove }) {
  const [confirming, setConfirming] = useState(false);

  async function remove() {
    if (await onRemove()) setConfirming(false);
  }

  return (
    <>
      <table className="license-table">
        <thead>
          <tr>
            <th scope="col">Feature</th>
            <th scope="col">Access</th>
          </tr>
        </thead>
        <tbody>
          {license.features.map((feature) => (
            <tr key={feature.id}>
              <th scope="row">{feature.name}</th>
              <td>
                <span
                  className={feature.unlocked ? 'license-badge license-badge-on' : 'license-badge'}
                >
                  {feature.unlocked ? 'Unlocked' : 'Locked'}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {license.status && (
        <div className="profile-actions">
          {confirming ? (
            <>
              <button type="button" className="settings-delete" disabled={busy} onClick={remove}>
                Yes, remove license
              </button>
              <button type="button" className="profile-link" onClick={() => setConfirming(false)}>
                Cancel
              </button>
            </>
          ) : (
            <button type="button" className="settings-delete" onClick={() => setConfirming(true)}>
              Remove license
            </button>
          )}
        </div>
      )}
    </>
  );
}

import { useEffect, useState } from 'react';
import { getLicense, removeLicense, setLicense } from '../../../../api/license/index.js';
import { LicenseActivate } from './LicenseActivate.jsx';
import { LicenseDetails } from './LicenseDetails.jsx';
import { LicenseRequest } from './LicenseRequest.jsx';
import { LicenseSummary } from './LicenseSummary.jsx';
import { LicenseTabs } from './LicenseTabs.jsx';
import './LicenseCard.css';

const message = (err) => (err instanceof Error ? err.message : String(err));

/** The tabs on offer, the first being the one to open with. */
function tabsFor(license) {
  const activate = { id: 'activate', label: license.status ? 'Change key' : 'Activate' };
  const request = { id: 'request', label: 'Request a license' };
  if (!license.addons_installed) return [request, activate];
  const features = { id: 'features', label: 'Features' };
  return license.status ? [features, activate, request] : [activate, request, features];
}

/**
 * The Pro license of this computer: what it unlocks, a new key, or how to ask for one.
 * @param {object} props
 * @param {() => void} props.onShowPlans Opens the comparison of the plans.
 */
export function LicenseCard({ onShowPlans }) {
  const [license, setInfo] = useState(null);
  const [chosen, setChosen] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getLicense()
      .then(setInfo)
      .catch((err) => setError(message(err)));
  }, []);

  async function change(call) {
    setError('');
    setBusy(true);
    try {
      setInfo(await call());
      return true;
    } catch (err) {
      setError(message(err));
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function activate(key) {
    const taken = await change(() => setLicense(key));
    if (taken) setChosen('features');
    return taken;
  }

  const tabs = license ? tabsFor(license) : [];
  const selected = chosen || tabs[0]?.id;

  return (
    <section className="profile-card" aria-labelledby="license-title">
      <h3 id="license-title" className="settings-danger-title">
        License
      </h3>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {license && (
        <>
          <LicenseSummary license={license} />
          {!license.addons_installed && (
            <p className="muted license-note">
              No add-ons installed. You can request a license now; activating it needs the add-ons.
            </p>
          )}
          <LicenseTabs
            tabs={tabs}
            selected={selected}
            onSelect={(id) => {
              setError('');
              setChosen(id);
            }}
          />
          <div
            id="license-tabpanel"
            className="license-tabpanel"
            role="tabpanel"
            aria-labelledby={`license-tab-${selected}`}
          >
            {selected === 'features' && (
              <LicenseDetails
                license={license}
                busy={busy}
                onRemove={() => change(removeLicense)}
              />
            )}
            {selected === 'activate' && (
              <LicenseActivate busy={busy} onSave={activate} onError={setError} />
            )}
            {selected === 'request' && (
              <LicenseRequest types={license.types ?? []} onShowPlans={onShowPlans} />
            )}
          </div>
        </>
      )}
    </section>
  );
}

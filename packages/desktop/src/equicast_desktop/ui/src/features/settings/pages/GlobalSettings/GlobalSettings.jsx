import '../Settings/Settings.css';
import { useRef, useState } from 'react';
import { CompactBar } from '../../../../shared/components/CompactBar/CompactBar.jsx';
import { AddonSlot } from '../../../../shared/components/AddonSlot/AddonSlot.jsx';
import { CommunityIsinCard } from '../../components/CommunityIsinCard/CommunityIsinCard.jsx';
import { LicenseCard } from '../../components/LicenseCard/LicenseCard.jsx';
import { MarketDataCard } from '../../components/MarketDataCard/MarketDataCard.jsx';
import { LoggingCard } from '../../components/LoggingCard/LoggingCard.jsx';
import { ResetCacheCard } from '../../components/ResetCacheCard/ResetCacheCard.jsx';
import { LicensePlans } from '../LicensePlans/LicensePlans.jsx';

/** What belongs to this computer rather than to an account: the community ISIN list, the cache, the license and the logs. */
/**
 * @param {object} props
 * @param {() => void} [props.onBack] Given before sign-in, when there is no dock to go back with.
 * @param {() => void} [props.onShowPlans] Opens the plans elsewhere; without it they open here.
 */
export function GlobalSettings({ onBack, onShowPlans }) {
  // Before sign-in there is no router, so the plans are held here.
  const [plansOpen, setPlansOpen] = useState(false);
  const [addonProps] = useState({});
  const headingRef = useRef(null);
  if (plansOpen) return <LicensePlans onBack={() => setPlansOpen(false)} />;
  return (
    <section className="profile" aria-labelledby="global-settings-title">
      <CompactBar headingRef={headingRef} name="App settings" />
      <h2 id="global-settings-title" className="eyebrow">
        App settings
      </h2>
      <div className="settings-heading">
        <h1 ref={headingRef} className="page-title">
          App settings
        </h1>
        {onBack && (
          <button type="button" className="profile-link profile-back" onClick={onBack}>
            <span aria-hidden="true">←</span> Back
          </button>
        )}
      </div>
      <p className="muted">These apply to everyone who uses equiCast on this computer.</p>
      <div className="settings-layout">
        <div className="settings-pair settings-pair-even">
          <CommunityIsinCard />
          <ResetCacheCard />
        </div>
        <MarketDataCard />
        <LicenseCard onShowPlans={onShowPlans ?? (() => setPlansOpen(true))} />
        <LoggingCard />
        <AddonSlot slot="settings" props={addonProps} />
      </div>
    </section>
  );
}

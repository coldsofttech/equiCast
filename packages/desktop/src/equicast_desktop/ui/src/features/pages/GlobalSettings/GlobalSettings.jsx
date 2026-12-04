import '../Settings/Settings.css';
import { CommunityIsinCard } from '../../components/CommunityIsinCard/CommunityIsinCard.jsx';
import { LoggingCard } from '../../components/LoggingCard/LoggingCard.jsx';
import { ResetCacheCard } from '../../components/ResetCacheCard/ResetCacheCard.jsx';
import { ScreenerDataCard } from '../../components/ScreenerDataCard/ScreenerDataCard.jsx';

/** What belongs to this computer rather than to an account: the Screener's data, the community ISIN list, the cache and the logs. */
/** @param {{ onBack?: () => void }} props */
export function GlobalSettings({ onBack }) {
  return (
    <section className="profile" aria-labelledby="global-settings-title">
      <h2 id="global-settings-title" className="eyebrow">
        App settings
      </h2>
      <div className="settings-heading">
        <h1 className="page-title">App settings</h1>
        {onBack && (
          <button type="button" className="profile-link profile-back" onClick={onBack}>
            <span aria-hidden="true">←</span> Back
          </button>
        )}
      </div>
      <p className="muted">These apply to everyone who uses equiCast on this computer.</p>
      <div className="settings-layout">
        <ScreenerDataCard />
        <div className="settings-pair settings-pair-even">
          <CommunityIsinCard />
          <ResetCacheCard />
        </div>
        <LoggingCard />
      </div>
    </section>
  );
}

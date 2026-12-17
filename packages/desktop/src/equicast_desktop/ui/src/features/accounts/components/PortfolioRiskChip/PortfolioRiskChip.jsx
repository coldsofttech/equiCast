import './PortfolioRiskChip.css';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';
import { RiskChip } from '../../../../shared/components/RiskChip/RiskChip.jsx';
import { percentText } from '../../../../utils/percent.js';
import { dayText } from '../../../../utils/riskText.js';
import { ProNote } from '../../../../shared/components/ProNote/ProNote.jsx';
import { RiskComposition } from '../RiskComposition/RiskComposition.jsx';
import { RiskContributors } from '../RiskContributors/RiskContributors.jsx';
import { RiskUnrated } from '../RiskUnrated/RiskUnrated.jsx';

/**
 * The risk of a pie or account as a heading chip. Percentages only, so there is nothing to hide
 * with balances.
 *
 * @param {object} props
 * @param {import('../../../../api/accounts/risk.js').PortfolioRisk | null} props.data
 * @param {boolean} props.failed
 * @param {string} [props.view] `single` or `composition`.
 */
export function PortfolioRiskChip({ data, failed, view = 'single' }) {
  if (!data && failed) return <span className="chip">Risk unavailable</span>;
  if (!data) {
    return (
      <span className="chip chip-skeleton" role="status" aria-busy="true">
        <span className="visually-hidden">Loading risk…</span>
        <SkeletonBlock width="5.5rem" height="0.9rem" radius="999px" />
      </span>
    );
  }
  return (
    <RiskChip risk={data}>
      <div className="portfolio-risk">
        {view === 'composition' && data.composition && <RiskComposition rows={data.composition} />}
        {data.total > 0 && (
          <p className="portfolio-risk__note">
            Measured from {percentText(data.coverage)} of your value.
          </p>
        )}
        {data.window && <p className="portfolio-risk__note">As of {dayText(data.window.end)}.</p>}
        {data.contributors && <RiskContributors rows={data.contributors} />}
        <RiskUnrated rows={data.unrated} />
        {data.pro_locked && (
          <ProNote compact>the value by risk level and what drives this risk.</ProNote>
        )}
      </div>
    </RiskChip>
  );
}

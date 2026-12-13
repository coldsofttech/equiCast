import { TypeBadge } from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { RiskChip } from '../../../../shared/components/RiskChip/RiskChip.jsx';
import { WatchStar } from '../../../../shared/components/WatchStar/WatchStar.jsx';
import { AccountChip } from '../AccountChip/AccountChip.jsx';
import { HoldingLogo } from '../HoldingLogo/HoldingLogo.jsx';
import { IsinCard } from '../IsinCard/IsinCard.jsx';
import { LivePrice } from '../LivePrice/LivePrice.jsx';

/**
 * The page's heading: logo, name, badges and the live price.
 * @param {{
 *   headingRef: import('react').Ref<HTMLDivElement>,
 *   instrument: {
 *     symbol: string,
 *     name?: string,
 *     exchange?: string,
 *     quote_type?: string,
 *     tax_domicile?: string,
 *   },
 *   marketOpen: boolean | null,
 *   showIsin: boolean,
 *   accounts: any[],
 *   account?: { id: number } | null,
 *   onPick: (id: any) => void,
 *   risk?: import('../../../../shared/components/RiskDetails/RiskDetails.jsx').Risk | null,
 *   live?: any,
 * }} props
 */
export function HoldingHeading({
  headingRef,
  instrument,
  marketOpen,
  showIsin,
  accounts,
  account,
  onPick,
  risk,
  live,
}) {
  return (
    <div className="page-heading" ref={headingRef}>
      <div className="account-card-summary">
        <HoldingLogo instrument={instrument} className="holding-logo" size={72} />
        <div className="holding-heading">
          <h2 className="eyebrow">Holding</h2>
          <div className="holding-title-row">
            <h1 id="holding-title" className="page-title">
              {instrument.name || instrument.symbol}
            </h1>
            <WatchStar symbol={instrument.symbol} page />
          </div>
          <p className="muted">{instrument.symbol}</p>
          <div className="holding-badges">
            {marketOpen !== null && (
              <span className={`chip ${marketOpen ? 'market-open' : 'market-closed'}`}>
                {marketOpen ? 'Market open' : 'Market closed'}
              </span>
            )}
            {instrument.exchange && <span className="chip">{instrument.exchange}</span>}
            <TypeBadge type={instrument.quote_type} />
            {risk && <RiskChip key={instrument.symbol} risk={risk} />}
            {instrument.tax_domicile && <span className="chip">{instrument.tax_domicile}</span>}
            {showIsin && (
              <IsinCard
                key={`${instrument.symbol}|${instrument.exchange}`}
                instrument={instrument}
              />
            )}
            <AccountChip accounts={accounts} selectedId={account?.id ?? null} onSelect={onPick} />
          </div>
        </div>
      </div>
      <LivePrice quote={live} />
    </div>
  );
}

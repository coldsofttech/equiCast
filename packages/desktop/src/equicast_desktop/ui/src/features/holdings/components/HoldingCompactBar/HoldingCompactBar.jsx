import { TypeBadge } from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { RiskChip } from '../../../../shared/components/RiskChip/RiskChip.jsx';
import { CompactFigures } from '../CompactFigures/CompactFigures.jsx';
import { HoldingLogo } from '../HoldingLogo/HoldingLogo.jsx';
import { LivePrice } from '../LivePrice/LivePrice.jsx';

/**
 * The slim bar fixed to the top once the page heading has scrolled away.
 * @param {{
 *   instrument: { symbol: string, name?: string, exchange?: string, quote_type?: string },
 *   marketOpen: boolean | null,
 *   account?: { name: string } | null,
 *   risk?: import('../../../../shared/components/RiskDetails/RiskDetails.jsx').Risk | null,
 *   live?: any,
 *   owned?: any,
 *   currency?: string,
 *   balancesHidden?: boolean,
 * }} props
 */
export function HoldingCompactBar({
  instrument,
  marketOpen,
  account,
  risk,
  live,
  owned,
  currency,
  balancesHidden,
}) {
  const state = marketOpen === null ? '' : marketOpen ? ' market-open' : ' market-closed';
  return (
    <div
      className={`holding-compact${state}`}
      title={marketOpen === null ? undefined : marketOpen ? 'Market open' : 'Market closed'}
    >
      <HoldingLogo instrument={instrument} className="holding-compact-logo" />
      <span className="holding-compact-name">{instrument.name || instrument.symbol}</span>
      {instrument.exchange && <span className="chip">{instrument.exchange}</span>}
      <TypeBadge type={instrument.quote_type} />
      {risk && <RiskChip key={instrument.symbol} risk={risk} />}
      {account && <span className="chip account-chip">{account.name}</span>}
      {live && (
        <span className="holding-compact-price">
          <LivePrice quote={live} compact />
        </span>
      )}
      {owned && (
        <CompactFigures holding={owned} currency={currency} balancesHidden={balancesHidden} />
      )}
    </div>
  );
}

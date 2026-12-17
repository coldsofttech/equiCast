import { Transactions } from '../../../../shared/components/Transactions/Transactions.jsx';
import { LazySection } from '../LazySection/LazySection.jsx';
import { PieAllocations } from '../PieAllocations/PieAllocations.jsx';

/**
 * The pie's growth, allocations, heatmap and transactions, each held back until it is near the
 * viewport. A pie with no holdings has none to show.
 * @param {object} props
 * @param {number} props.accountId
 * @param {number} props.pieId
 * @param {{symbol: string, base_currency?: string}[]} props.holdings
 * @param {Record<string, {name: string, icon_url: string}>} props.instruments
 * @param {string[]} props.held The tickers the account holds directly.
 * @param {string | null} props.dataKey Changes when what the pie holds does, to reload the cards.
 * @param {boolean} props.heatmapReady False holds the heatmap back behind a placeholder.
 * @param {(amount: number) => string} props.money
 * @param {string} props.currency
 * @param {boolean} props.balancesHidden
 * @param {() => void} props.onChanged
 */
export function PieActivity({
  holdings,
  instruments,
  held,
  dataKey,
  heatmapReady,
  money,
  ...rest
}) {
  if (holdings.length === 0) return null;
  return (
    <>
      <LazySection key={`allocations-${rest.pieId}`} size="tall">
        <PieAllocations
          accountId={rest.accountId}
          pieId={rest.pieId}
          refreshKey={dataKey}
          holdings={holdings}
          instruments={instruments}
          money={money}
          heatmapReady={heatmapReady}
        />
      </LazySection>
      <LazySection key={`transactions-${rest.pieId}`} size="medium">
        <Transactions
          {...rest}
          key={rest.pieId}
          refreshKey={dataKey}
          choices={holdings.map(({ symbol, base_currency }) => ({
            symbol,
            currency: base_currency,
          }))}
          held={held}
        />
      </LazySection>
    </>
  );
}

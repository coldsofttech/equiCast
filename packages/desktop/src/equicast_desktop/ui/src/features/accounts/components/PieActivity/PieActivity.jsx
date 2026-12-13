import { Transactions } from '../../../../shared/components/Transactions/Transactions.jsx';
import { PieAllocations } from '../PieAllocations/PieAllocations.jsx';

/**
 * The pie's growth, allocations and transactions. A pie with no holdings has none to show.
 * @param {object} props
 * @param {number} props.accountId
 * @param {number} props.pieId
 * @param {{symbol: string, base_currency?: string}[]} props.holdings
 * @param {Record<string, {name: string, icon_url: string}>} props.instruments
 * @param {(amount: number) => string} props.money
 * @param {string} props.currency
 * @param {boolean} props.balancesHidden
 * @param {() => void} props.onChanged
 */
export function PieActivity({ holdings, instruments, money, ...rest }) {
  if (holdings.length === 0) return null;
  return (
    <>
      <PieAllocations
        accountId={rest.accountId}
        pieId={rest.pieId}
        refreshKey={holdings}
        holdings={holdings}
        instruments={instruments}
        money={money}
      />
      <Transactions
        {...rest}
        key={rest.pieId}
        choices={holdings.map(({ symbol, base_currency }) => ({ symbol, currency: base_currency }))}
        held={Object.keys(instruments)}
      />
    </>
  );
}

import { Transactions } from '../../../../shared/components/Transactions/Transactions.jsx';

/**
 * The account's transactions, with what it holds offered when adding one.
 * @param {object} props
 * @param {number} props.accountId
 * @param {{symbol: string}[]} props.combined Everything held, directly and through pies.
 * @param {{ticker: string, base_currency?: string}[]} props.holdings The direct holdings.
 * @param {{id: number, name: string, holdings: {symbol: string, base_currency?: string}[]}[]} props.pies
 * @param {string} props.currency
 * @param {boolean} props.balancesHidden
 * @param {() => void} props.onChanged
 */
export function AccountTransactions({ combined, holdings, pies, ...rest }) {
  const inPies = pies.flatMap((pie) => pie.holdings);
  return (
    <Transactions
      {...rest}
      choices={combined.map(({ symbol }) => ({
        symbol,
        currency:
          holdings.find((own) => own.ticker === symbol)?.base_currency ||
          inPies.find((own) => own.symbol === symbol)?.base_currency,
      }))}
      held={holdings.map((own) => own.ticker)}
      pies={pies.map(({ id, name }) => ({ id, name }))}
    />
  );
}

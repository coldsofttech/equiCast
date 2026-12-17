import { usePager } from '../../../../hooks/usePager.js';
import { changeText } from '../../../../utils/format.js';
import { profitClass } from '../../../../utils/profit.js';
import { HoldingCard } from '../../../../shared/components/HoldingCard/HoldingCard.jsx';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { sortHoldings } from '../../utils/sortHoldings.js';
import { defaultPageSize } from '../../../../utils/pageSize.js';

const HIDDEN = '••••••';

/**
 * @param {number | null} value
 * @returns {string}
 */
const percent = (value) => (value === null ? '—' : `${value.toFixed(2)}%`);

/**
 * A pie's holdings with their actual and target weights, sorted and split into pages with a
 * rows-per-page choice.
 *
 * @param {object} props
 * @param {any[]} props.holdings
 * @param {Record<string, any>} props.instruments Instrument details by symbol.
 * @param {{ key: string, ascending: boolean }} props.sort
 * @param {(value: number) => string} props.money
 * @param {boolean} props.balancesHidden
 */
export function PieHoldingList({ holdings, instruments, sort, money, balancesHidden }) {
  const sorted = sortHoldings(
    holdings.map((holding) => {
      const cost = holding.quantity * holding.average_price;
      const gain = (holding.value ?? cost) - cost;
      return {
        holding,
        gain,
        name: instruments[holding.symbol]?.name ?? '',
        ticker: holding.symbol,
        value: holding.value ?? cost,
        profit: gain,
        profit_pct: cost > 0 ? (gain / cost) * 100 : 0,
        price: holding.value === null ? null : 1,
      };
    }),
    sort,
  );
  const pager = usePager(sorted, defaultPageSize(), `${sort.key}|${sort.ascending}`);
  return (
    <>
      <ul className="holding-list">
        {pager.shown.map(({ holding, gain, profit_pct: gainPct }) => {
          const instrument = instruments[holding.symbol];
          return (
            <HoldingCard
              key={holding.symbol}
              ticker={holding.symbol}
              name={instrument?.name}
              instrumentType={instrument?.instrument_type}
              iconUrl={instrument?.icon_url}
              quantity={holding.quantity}
              delisted={holding.delisted}
              detail={
                <span title="Actual % / allocated %">
                  {percent(holding.actual_pct)} / {percent(holding.target_pct)}
                </span>
              }
              value={holding.value === null ? '—' : balancesHidden ? HIDDEN : money(holding.value)}
            >
              <span className={profitClass(gain, 'muted')}>
                {balancesHidden ? '••••' : changeText(money, gain, gainPct)}
              </span>
            </HoldingCard>
          );
        })}
      </ul>
      <Pager
        label="Pie holding pages"
        page={pager.page}
        pages={pager.pages}
        onPage={pager.setPage}
        pageSize={pager.pageSize}
        onPageSize={pager.setPageSize}
      />
    </>
  );
}

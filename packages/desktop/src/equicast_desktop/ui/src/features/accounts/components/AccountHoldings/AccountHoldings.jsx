import { BsPlusLg } from 'react-icons/bs';
import { usePager } from '../../../../hooks/usePager.js';
import { changeText } from '../../../../utils/format.js';
import { profitClass } from '../../../../utils/profit.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { HoldingCard } from '../../../../shared/components/HoldingCard/HoldingCard.jsx';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { SortMenu } from '../../../../shared/components/SortMenu/SortMenu.jsx';
import { HOLDING_SORT_OPTIONS } from '../../utils/sortHoldings.js';
import { defaultPageSize } from '../../../../utils/pageSize.js';

const HIDDEN = '••••••';

/**
 * The account's direct holdings, sorted and split into pages with a rows-per-page choice.
 *
 * @param {object} props
 * @param {any[]} props.holdings All holdings, used to tell an empty account from an empty page.
 * @param {any[]} props.sorted The holdings in display order.
 * @param {{ key: string, ascending: boolean }} props.sort
 * @param {(key: string) => void} props.onSort
 * @param {() => void} props.onAdd
 * @param {Record<string, { icon_url?: string }>} props.instruments Icons by upper-case ticker.
 * @param {(value: number) => string} props.money
 * @param {boolean} props.balancesHidden
 */
export function AccountHoldings({
  holdings,
  sorted,
  sort,
  onSort,
  onAdd,
  instruments,
  money,
  balancesHidden,
}) {
  const pager = usePager(sorted, defaultPageSize(), `${sort.key}|${sort.ascending}`);
  return (
    <section aria-labelledby="holdings-title">
      <div className="account-section-heading">
        <h2 id="holdings-title" className="account-section-title">
          Holdings
        </h2>
        <div className="account-section-actions">
          <SortMenu
            label="Sort holdings"
            options={HOLDING_SORT_OPTIONS}
            sort={sort}
            onSelect={onSort}
          />
          <button
            type="button"
            className="button-outline account-add"
            aria-label="Add Holding"
            title="Add Holding"
            onClick={onAdd}
          >
            <BsPlusLg aria-hidden="true" />
          </button>
        </div>
      </div>
      {holdings.length === 0 ? (
        <div className="profile-card">
          <EmptyState
            title="No direct holdings"
            description="Holdings added straight to this account (not inside a pie) will show up here."
          />
        </div>
      ) : (
        <>
          <ul className="holding-list">
            {pager.shown.map((holding) => (
              <HoldingCard
                key={holding.id}
                ticker={holding.ticker}
                name={holding.name}
                instrumentType={holding.instrument_type}
                iconUrl={instruments[holding.ticker.toUpperCase()]?.icon_url}
                quantity={holding.quantity}
                delisted={holding.delisted}
                value={balancesHidden ? HIDDEN : money(holding.value)}
              >
                <span className={profitClass(holding.price == null ? 0 : holding.profit, 'muted')}>
                  {balancesHidden
                    ? '••••'
                    : holding.price == null
                      ? holding.delisted || holding.noPrice
                        ? '—'
                        : 'Loading…'
                      : changeText(money, holding.profit, holding.profit_pct)}
                </span>
              </HoldingCard>
            ))}
          </ul>
          <Pager
            label="Holding pages"
            page={pager.page}
            pages={pager.pages}
            onPage={pager.setPage}
            pageSize={pager.pageSize}
            onPageSize={pager.setPageSize}
          />
        </>
      )}
    </section>
  );
}

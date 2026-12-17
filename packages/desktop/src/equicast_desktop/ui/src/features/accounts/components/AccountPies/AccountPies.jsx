import { BsPlusLg } from 'react-icons/bs';
import { usePager } from '../../../../hooks/usePager.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { SortMenu } from '../../../../shared/components/SortMenu/SortMenu.jsx';
import { HOLDING_SORT_OPTIONS } from '../../utils/sortHoldings.js';
import { PieCard } from '../PieCard/PieCard.jsx';
import { defaultPageSize } from '../../../../utils/pageSize.js';

/**
 * The account's pies, sorted and split into pages with a rows-per-page choice.
 *
 * @param {object} props
 * @param {number} props.accountId
 * @param {any[]} props.pies All pies, used to tell an empty account from an empty page.
 * @param {any[]} props.sorted The pies in display order.
 * @param {{ key: string, ascending: boolean }} props.sort
 * @param {(key: string) => void} props.onSort
 * @param {() => void} props.onAdd
 * @param {(value: number) => string} props.money
 * @param {boolean} props.balancesHidden
 */
export function AccountPies({
  accountId,
  pies,
  sorted,
  sort,
  onSort,
  onAdd,
  money,
  balancesHidden,
}) {
  const pager = usePager(sorted, defaultPageSize(), `${sort.key}|${sort.ascending}`);
  return (
    <section aria-labelledby="pies-title">
      <div className="account-section-heading">
        <h2 id="pies-title" className="account-section-title">
          Pies
        </h2>
        <div className="account-section-actions">
          <SortMenu
            label="Sort pies"
            options={HOLDING_SORT_OPTIONS}
            sort={sort}
            onSelect={onSort}
          />
          <button
            type="button"
            className="button-outline account-add"
            aria-label="Add Pie"
            title="Add Pie"
            onClick={onAdd}
          >
            <BsPlusLg aria-hidden="true" />
          </button>
        </div>
      </div>
      {pies.length === 0 ? (
        <div className="profile-card">
          <EmptyState
            title="No pies yet"
            description="A pie holds a 100%-allocated slice of this account across one or more tickers."
          />
        </div>
      ) : (
        <>
          <ul className="holding-list">
            {pager.shown.map((pie) => (
              <PieCard
                key={pie.id}
                accountId={accountId}
                pie={pie}
                money={money}
                balancesHidden={balancesHidden}
              />
            ))}
          </ul>
          <Pager
            label="Pie pages"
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

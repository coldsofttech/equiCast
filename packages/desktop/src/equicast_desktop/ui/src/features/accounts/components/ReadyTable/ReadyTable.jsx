import { formatPrice, formatShares } from '../../../../utils/format.js';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import {
  InstrumentIcon,
  TypeBadge,
} from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { SortHead } from '../../../../shared/components/SortHead/SortHead.jsx';

/**
 * @typedef {{ ticker: string, quantity: number, average_price: number, existing: boolean,
 *   currency?: string, fx_rate?: number, original_price?: number }} Position
 * @typedef {{ name: string, type: string, icon: string, currency: string }} Details
 */

/**
 * The positions of an import that are ready to be saved, one page at a time, each with a tick to
 * import it.
 *
 * @param {{ rows: Position[], pager: { page: number, pages: number, shown: Position[],
 *   setPage: (page: number) => void, pageSize: number, setPageSize: (size: number) => void },
 *   details: Record<string, Details>, chosen: Set<string>,
 *   onToggle: (ticker: string) => void, onToggleAll: () => void,
 *   sort: { key: string, ascending: boolean }, onSort: (key: string) => void,
 *   showRates: boolean, currency: string }} props
 */
export function ReadyTable({
  rows,
  pager,
  details,
  chosen,
  onToggle,
  onToggleAll,
  sort,
  onSort,
  showRates,
  currency,
}) {
  return (
    <>
      <table className="screener-table import-table import-table-ready">
        <thead>
          <tr>
            <th scope="col">
              <input
                type="checkbox"
                aria-label="Select all shown"
                checked={rows.every((item) => chosen.has(item.ticker))}
                onChange={onToggleAll}
              />
            </th>
            <SortHead id="ticker" sort={sort} onSort={onSort}>
              Holding
            </SortHead>
            <SortHead id="type" sort={sort} onSort={onSort}>
              Type
            </SortHead>
            <SortHead id="status" sort={sort} onSort={onSort}>
              Status
            </SortHead>
            <SortHead id="shares" sort={sort} onSort={onSort} align="num">
              Shares
            </SortHead>
            {showRates && (
              <>
                <th scope="col" className="num import-wide">
                  Original price
                </th>
                <th scope="col" className="num">
                  FX rate
                </th>
              </>
            )}
            <SortHead id="price" sort={sort} onSort={onSort} align="num">
              Average price
            </SortHead>
          </tr>
        </thead>
        <tbody>
          {pager.shown.map((item) => (
            <tr key={item.ticker}>
              <td>
                <input
                  type="checkbox"
                  aria-label={`Import ${item.ticker}`}
                  checked={chosen.has(item.ticker)}
                  onChange={() => onToggle(item.ticker)}
                />
              </td>
              <td>
                <span className="instrument-name">
                  <InstrumentIcon
                    url={details[item.ticker]?.icon}
                    symbol={item.ticker}
                    type={details[item.ticker]?.type}
                  />
                  <strong>{item.ticker}</strong>
                  {details[item.ticker]?.name && (
                    <span className="muted">{details[item.ticker].name}</span>
                  )}
                </span>
              </td>
              <td>
                <TypeBadge type={details[item.ticker]?.type} />
              </td>
              <td>
                <span className="chip">{item.existing ? 'Held' : 'New'}</span>
              </td>
              <td className="num">{formatShares(item.quantity)}</td>
              {showRates && (
                <>
                  <td className="num import-wide">
                    {item.original_price
                      ? formatPrice(item.original_price, item.currency || currency)
                      : '–'}
                  </td>
                  <td className="num">{item.original_price ? item.fx_rate : '–'}</td>
                </>
              )}
              <td className="num">
                {/* An import's average price is already in the default currency. */}
                {formatPrice(item.average_price, currency)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <Pager
        label="Ready to import pages"
        page={pager.page}
        pages={pager.pages}
        onPage={pager.setPage}
        pageSize={pager.pageSize}
        onPageSize={pager.setPageSize}
      />
    </>
  );
}

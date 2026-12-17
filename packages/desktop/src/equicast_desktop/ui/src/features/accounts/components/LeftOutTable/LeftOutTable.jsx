import { usePager } from '../../../../hooks/usePager.js';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { SortHead } from '../../../../shared/components/SortHead/SortHead.jsx';
import { defaultPageSize } from '../../../../utils/pageSize.js';

/**
 * @typedef {{ row_number: number, ticker: string | null, reason: string }} InvalidRow
 */

/**
 * The rows of a file that were left out, and why, one page at a time.
 *
 * @param {{ rows: InvalidRow[], sort: { key: string, ascending: boolean },
 *   onSort: (key: string) => void }} props
 */
export function LeftOutTable({ rows, sort, onSort }) {
  const pager = usePager(rows, defaultPageSize(), `${sort.key}|${sort.ascending}`);
  return (
    <>
      <table className="screener-table import-table import-table-errors">
        <thead>
          <tr>
            <SortHead id="row" sort={sort} onSort={onSort}>
              Row
            </SortHead>
            <SortHead id="ticker" sort={sort} onSort={onSort}>
              Ticker
            </SortHead>
            <SortHead id="reason" sort={sort} onSort={onSort}>
              Reason
            </SortHead>
          </tr>
        </thead>
        <tbody>
          {pager.shown.map((row) => (
            <tr key={row.row_number}>
              <td>{row.row_number}</td>
              <td>{row.ticker ?? '—'}</td>
              <td>{row.reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <Pager
        label="Left out pages"
        page={pager.page}
        pages={pager.pages}
        onPage={pager.setPage}
        pageSize={pager.pageSize}
        onPageSize={pager.setPageSize}
      />
    </>
  );
}

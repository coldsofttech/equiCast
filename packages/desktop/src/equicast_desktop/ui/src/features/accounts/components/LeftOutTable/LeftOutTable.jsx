import config from '../../../../config/config.js';
import { usePager } from '../../../../hooks/usePager.js';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { SortHeader } from '../../../screener/components/ScreenerResults/SortHeader.jsx';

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
  const pager = usePager(rows, config.imports.pageSize, `${sort.key}|${sort.ascending}`);
  return (
    <>
      <table className="screener-table import-table import-table-errors">
        <thead>
          <tr>
            <SortHeader id="row" sort={sort} onSort={onSort}>
              Row
            </SortHeader>
            <SortHeader id="ticker" sort={sort} onSort={onSort}>
              Ticker
            </SortHeader>
            <SortHeader id="reason" sort={sort} onSort={onSort}>
              Reason
            </SortHeader>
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
      <Pager page={pager.page} pages={pager.pages} onPage={pager.setPage} />
    </>
  );
}

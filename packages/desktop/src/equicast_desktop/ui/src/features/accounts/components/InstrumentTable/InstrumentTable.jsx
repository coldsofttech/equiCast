import { SymbolSearch } from '../../../../shared/components/SymbolSearch/SymbolSearch.jsx';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { usePager } from '../../../../hooks/usePager.js';
import config from '../../../../config/config.js';

/**
 * @typedef {{ source_ticker: string, isin: string | null, currency: string | null,
 *   symbol: string | null, match: string, candidates: string[], rows: number }} Instrument
 */

/** Where an instrument's symbol came from, as a reader would say it. */
const MATCH = {
  saved: 'Saved',
  isin: 'Found by ISIN',
  ticker: 'Guessed',
  manual: 'Chosen',
  none: 'Not found',
};

/**
 * The symbol of each file ticker, with a way to correct it: type one, or find it in the market.
 *
 * @param {{ instruments: Instrument[], symbols: Record<string, string>,
 *   onChange: (ticker: string, symbol: string) => void,
 *   pies: { id: number, name: string }[], destinations: Record<string, number>,
 *   onDestination: (ticker: string, pieId: number) => void }} props
 */
export function InstrumentTable({
  instruments,
  symbols,
  onChange,
  pies,
  destinations,
  onDestination,
}) {
  const pager = usePager(instruments, config.imports.pageSize);
  return (
    <>
      <table
        className="screener-table import-table import-table-instruments"
        aria-label="Instruments"
      >
        <thead>
          <tr>
            <th scope="col">In your file</th>
            <th scope="col" className="num">
              Rows
            </th>
            <th scope="col">Symbol</th>
            <th scope="col">Match</th>
            {pies.length > 0 && <th scope="col">Goes into</th>}
          </tr>
        </thead>
        <tbody>
          {pager.shown.map((item) => {
            const value = symbols[item.source_ticker] ?? item.symbol ?? '';
            return (
              <tr key={`${item.source_ticker}|${item.isin ?? ''}`}>
                <td>
                  <strong>{item.source_ticker}</strong>
                  {item.isin && <span className="muted"> {item.isin}</span>}
                </td>
                <td className="num">{item.rows}</td>
                <td>
                  <SymbolSearch
                    value={value}
                    onChange={(symbol) => onChange(item.source_ticker, symbol)}
                    label={`Symbol for ${item.source_ticker}`}
                    fallbackQuery={item.isin || item.source_ticker}
                    placeholder="Type a symbol, then press Enter"
                  />
                </td>
                <td>
                  <span className="chip">
                    {MATCH[/** @type {keyof typeof MATCH} */ (item.match)]}
                  </span>
                </td>
                {pies.length > 0 && (
                  <td>
                    <div className="login-field import-destination">
                      <select
                        aria-label={`Destination for ${item.source_ticker}`}
                        value={destinations[item.source_ticker] ?? 0}
                        onChange={(event) =>
                          onDestination(item.source_ticker, Number(event.target.value))
                        }
                      >
                        <option value={0}>The account</option>
                        {pies.map((pie) => (
                          <option key={pie.id} value={pie.id}>
                            {pie.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
      <Pager page={pager.page} pages={pager.pages} onPage={pager.setPage} />
    </>
  );
}

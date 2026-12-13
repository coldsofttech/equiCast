import { WatchStar } from '../../../../shared/components/WatchStar/WatchStar.jsx';
import './ScreenerTable.css';
import { Link } from 'react-router-dom';
import config from '../../../../config/config.json';
import { Sparkline } from '../../../../charts/price/Sparkline.jsx';
import { InstrumentIcon } from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { formatPrice, formatSize } from '../../../../utils/format.js';
import { SORTS } from '../../helpers/screenerFilters.js';
import { SortHeader } from './SortHeader.jsx';

const PERCENT_DECIMALS = config.format.percentDecimals;
const DATE_FORMAT = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeZone: 'UTC' });
const VOLUME_FORMAT = new Intl.NumberFormat(undefined, {
  notation: 'compact',
  maximumFractionDigits: 1,
});

/**
 * The matching instruments, sorted by the chosen column; `info` says which columns the type has.
 * @param {{
 *   rows: {
 *     symbol: string,
 *     name?: string,
 *     icon_url?: string,
 *     instrument_type?: string,
 *     currency?: string,
 *     price?: number,
 *     change_percent?: number | null,
 *     cagr?: number | null,
 *     trend?: number[],
 *     in_scope?: boolean,
 *     market_cap_usd?: number,
 *     avg_volume?: number | null,
 *     volatility?: number | null,
 *     expiry?: number | null,
 *   }[],
 *   busy?: boolean,
 *   sort: {key: string, ascending: boolean},
 *   info: {growth?: boolean, cap?: string, volume?: boolean, volatility?: boolean, contracts?: boolean},
 *   growthYears?: number,
 *   onSort: (key: string) => void,
 * }} props
 */
export function ScreenerTable({ rows, busy, sort, info, growthYears = 1, onSort: changeSort }) {
  return (
    <div className="screener-table-wrap" aria-busy={busy}>
      <table className="screener-table">
        <caption className="visually-hidden">Screener results, sorted by {SORTS[sort.key]}</caption>
        <thead>
          <tr>
            <SortHeader id="symbol" sort={sort} onSort={changeSort}>
              Instrument
            </SortHeader>
            <SortHeader id="price" sort={sort} onSort={changeSort} align="num">
              Price
            </SortHeader>
            <SortHeader id="change" sort={sort} onSort={changeSort} align="num">
              Day change
            </SortHeader>
            {info.growth && (
              <th scope="col" className="screener-cagr">
                <span className="visually-hidden">{growthYears}-year trend</span>
              </th>
            )}
            {info.growth && (
              <SortHeader
                id="cagr"
                sort={sort}
                onSort={changeSort}
                align="num"
                className="screener-cagr"
              >
                {growthYears}-year growth
              </SortHeader>
            )}
            {info.volatility && (
              <SortHeader id="volatility" sort={sort} onSort={changeSort} align="num">
                Volatility
              </SortHeader>
            )}
            {info.contracts && (
              <SortHeader id="expiry" sort={sort} onSort={changeSort} align="num">
                Expiry
              </SortHeader>
            )}
            {info.volume && (
              <SortHeader id="volume" sort={sort} onSort={changeSort} align="num">
                Avg volume
              </SortHeader>
            )}
            {info.cap && (
              <SortHeader id="market_cap" sort={sort} onSort={changeSort} align="num">
                {info.cap}
              </SortHeader>
            )}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.symbol}>
              <td>
                <div className="screener-instrument">
                  <WatchStar symbol={row.symbol} />
                  <Link
                    className="screener-link"
                    to={`/holdings/${encodeURIComponent(row.symbol)}`}
                  >
                    <InstrumentIcon
                      url={row.icon_url}
                      symbol={row.symbol}
                      type={row.instrument_type}
                    />
                    <strong>{row.symbol}</strong>
                    <span className="muted screener-name">{row.name}</span>
                  </Link>
                </div>
              </td>
              <td className="num">{formatPrice(row.price, row.currency)}</td>
              <td
                className={`num ${row.change_percent == null ? '' : row.change_percent >= 0 ? 'screener-up' : 'screener-down'}`}
              >
                {row.change_percent == null
                  ? '—'
                  : `${row.change_percent >= 0 ? '+' : ''}${row.change_percent.toFixed(PERCENT_DECIMALS)}%`}
              </td>
              {info.growth && (
                <td
                  className={`screener-cagr ${row.cagr == null ? '' : row.cagr >= 0 ? 'screener-up' : 'screener-down'}`}
                >
                  {row.in_scope === false ? (
                    <span
                      className="screener-outside"
                      role="img"
                      aria-label={`${row.symbol} is outside your scope, so it has no chart`}
                    />
                  ) : (
                    <Sparkline
                      values={row.trend}
                      label={`${row.symbol} price over the last year`}
                    />
                  )}
                </td>
              )}
              {info.growth && (
                <td
                  className={`num screener-cagr ${row.cagr == null ? '' : row.cagr >= 0 ? 'screener-up' : 'screener-down'}`}
                >
                  {row.cagr == null ? (
                    row.trend?.length ? (
                      <span
                        title={`Listed less than ${growthYears} ${growthYears === 1 ? 'year' : 'years'}`}
                      >
                        <span aria-hidden="true">—</span>
                        <span className="visually-hidden">
                          Listed less than {growthYears} {growthYears === 1 ? 'year' : 'years'}
                        </span>
                      </span>
                    ) : (
                      '—'
                    )
                  ) : (
                    `${row.cagr >= 0 ? '+' : ''}${row.cagr.toFixed(PERCENT_DECIMALS)}%`
                  )}
                </td>
              )}
              {info.volatility && (
                <td className="num">
                  {row.volatility == null ? '—' : `${row.volatility.toFixed(PERCENT_DECIMALS)}%`}
                </td>
              )}
              {info.contracts && (
                <td className="num">
                  {row.expiry == null ? '—' : DATE_FORMAT.format(new Date(row.expiry * 1000))}
                </td>
              )}
              {info.volume && (
                <td className="num">
                  {row.avg_volume == null ? '—' : VOLUME_FORMAT.format(row.avg_volume)}
                </td>
              )}
              {info.cap && <td className="num">{formatSize(row.market_cap_usd)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

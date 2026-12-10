import '../../../../styles/filterPanel.css';
import {
  CURRENCIES,
  FUTURE_CATEGORIES,
  MARKET_CAPS,
  REGIONS,
  categoryOf,
  exchangeLabel,
} from '../../helpers/screenerFilters.js';
import { NumberField } from './NumberField.jsx';

/** How long ago a fund launched, in years, to choose from. */
const FUND_AGES = [1, 3, 5, 10];

/**
 * The filters of the Screener; `exchanges`, `sectors` and `industries` are the choices on offer.
 * @param {{
 *   filters: Record<string, string>,
 *   info: {region?: boolean, exchange?: boolean, valuation?: boolean, fund?: boolean, pe?: boolean, dividend?: boolean, growth?: boolean, noPrice?: boolean, volatility?: boolean, pair?: boolean, categories?: boolean, contracts?: boolean, coins?: boolean, volume?: boolean, beta?: string, cap?: string},
 *   growthYears?: number,
 *   exchanges: {code: string}[],
 *   sectors: {name: string}[],
 *   industries: {name: string}[],
 *   families?: {name: string}[],
 *   categories?: {name: string}[],
 *   onChange: (field: string, value: string) => void,
 *   onReset: () => void,
 * }} props
 */
export function ScreenerFilters({
  filters,
  info,
  growthYears = 1,
  exchanges,
  sectors,
  industries,
  families = [],
  categories = [],
  onChange: change,
  onReset,
}) {
  return (
    <form className="filter-panel" onSubmit={(event) => event.preventDefault()}>
      <div className="filter-panel-head">
        <h3>Filters</h3>
        <button type="button" className="filter-clear" onClick={onReset}>
          Reset
        </button>
      </div>

      <label className="filter-field">
        <span>Ticker or name</span>
        <input
          id="screener-text"
          type="search"
          autoComplete="off"
          value={filters.text}
          onChange={(event) => change('text', event.target.value)}
        />
      </label>

      {info.region && (
        <label className="filter-field">
          <span>Region</span>
          <select value={filters.region} onChange={(event) => change('region', event.target.value)}>
            <option value="">All regions</option>
            {Object.entries(REGIONS).map(([code, name]) => (
              <option key={code} value={code}>
                {name}
              </option>
            ))}
          </select>
        </label>
      )}

      {info.exchange && (
        <label className="filter-field">
          <span>Exchange</span>
          <select
            value={filters.exchange}
            onChange={(event) => change('exchange', event.target.value)}
          >
            <option value="">All exchanges</option>
            {exchanges.map((item) => (
              <option key={item.code} value={item.code}>
                {exchangeLabel(item.code)}
              </option>
            ))}
          </select>
        </label>
      )}

      {info.categories && (
        <label className="filter-field">
          <span>Category</span>
          <select
            value={categoryOf(filters.symbols) ?? ''}
            onChange={(event) =>
              change(
                'symbols',
                FUTURE_CATEGORIES.find((item) => item.name === event.target.value)?.symbols ?? '',
              )
            }
          >
            <option value="">All categories</option>
            {FUTURE_CATEGORIES.map((item) => (
              <option key={item.name} value={item.name}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
      )}

      {info.valuation && (
        <label className="filter-check">
          <input
            type="checkbox"
            checked={filters.duplicates === 'true'}
            onChange={(event) => change('duplicates', event.target.checked ? 'true' : '')}
          />
          <span>Include other exchanges&apos; listings of the same company</span>
        </label>
      )}

      {info.valuation && (
        <>
          <label className="filter-field">
            <span>Sector</span>
            <select
              value={filters.sector}
              onChange={(event) => change('sector', event.target.value)}
            >
              <option value="">All sectors</option>
              {sectors.map((item) => (
                <option key={item.name} value={item.name}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label className="filter-field">
            <span>Industry</span>
            <select
              value={filters.industry}
              onChange={(event) => change('industry', event.target.value)}
            >
              <option value="">All industries</option>
              {industries.map((item) => (
                <option key={item.name} value={item.name}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
        </>
      )}

      {info.cap && (
        <label className="filter-field">
          <span>{info.cap}</span>
          <select
            value={filters.marketCapMin}
            onChange={(event) => change('marketCapMin', event.target.value)}
          >
            {MARKET_CAPS.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
      )}

      {info.pair && (
        <div className="filter-pair">
          <label className="filter-field">
            <span>Base currency</span>
            <select
              value={filters.baseCurrency}
              onChange={(event) => change('baseCurrency', event.target.value)}
            >
              <option value="">Any</option>
              {CURRENCIES.map((code) => (
                <option key={code} value={code}>
                  {code}
                </option>
              ))}
            </select>
          </label>
          <label className="filter-field">
            <span>Quote currency</span>
            <select
              value={filters.quoteCurrency}
              onChange={(event) => change('quoteCurrency', event.target.value)}
            >
              <option value="">Any</option>
              {CURRENCIES.map((code) => (
                <option key={code} value={code}>
                  {code}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}

      {!info.noPrice && (
        <div className="filter-pair">
          <NumberField label="Price from" field="priceMin" filters={filters} onChange={change} />
          <NumberField label="Price to" field="priceMax" filters={filters} onChange={change} />
        </div>
      )}
      <div className="filter-pair">
        <NumberField
          label="Change from (%)"
          field="changeMin"
          filters={filters}
          onChange={change}
        />
        <NumberField label="Change to (%)" field="changeMax" filters={filters} onChange={change} />
      </div>
      {info.fund && (
        <>
          <label className="filter-field">
            <span>Fund family</span>
            <select
              value={filters.fundFamily}
              onChange={(event) => change('fundFamily', event.target.value)}
            >
              <option value="">All fund families</option>
              {families.map((item) => (
                <option key={item.name} value={item.name}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label className="filter-field">
            <span>Category</span>
            <select
              value={filters.fundCategory}
              onChange={(event) => change('fundCategory', event.target.value)}
              aria-describedby="screener-category-note"
            >
              <option value="">All categories</option>
              {categories.map((item) => (
                <option key={item.name} value={item.name}>
                  {item.name}
                </option>
              ))}
            </select>
            <small id="screener-category-note">
              Some listings, such as many Ireland-listed funds, have no category and are left out
              when one is chosen.
            </small>
          </label>
          <label className="filter-field">
            <span>Fund age</span>
            <select
              value={filters.fundAge}
              onChange={(event) => change('fundAge', event.target.value)}
            >
              <option value="">Any age</option>
              {FUND_AGES.map((years) => (
                <option key={years} value={years}>
                  {years}+ years
                </option>
              ))}
            </select>
          </label>
          <NumberField
            label="Expense ratio at most (%)"
            field="expenseMax"
            filters={filters}
            onChange={change}
          />
        </>
      )}
      {info.pe && (
        <NumberField label="P/E at most" field="peMax" filters={filters} onChange={change} />
      )}
      {info.dividend && (
        <NumberField
          label="Dividend yield at least (%)"
          field="yieldMin"
          filters={filters}
          onChange={change}
        />
      )}
      {info.beta && (
        <NumberField
          label={`Beta at most (${info.beta})`}
          field="betaMax"
          filters={filters}
          onChange={change}
        />
      )}
      {info.volume && (
        <NumberField
          label="Average volume at least"
          field="volumeMin"
          filters={filters}
          onChange={change}
        />
      )}
      {info.contracts && (
        <>
          <NumberField
            label="Expires within (days)"
            field="expiresWithin"
            filters={filters}
            onChange={change}
          />
          <NumberField
            label="Open interest at least"
            field="openInterestMin"
            filters={filters}
            onChange={change}
          />
        </>
      )}
      {info.coins && (
        <>
          <NumberField
            label="24h volume at least"
            field="volume24hMin"
            filters={filters}
            onChange={change}
          />
          <NumberField
            label="Circulating supply at least"
            field="supplyMin"
            filters={filters}
            onChange={change}
          />
        </>
      )}
      {info.volatility && (
        <NumberField
          label="Volatility at most (% a year)"
          field="volatilityMax"
          filters={filters}
          onChange={change}
        />
      )}
      {info.growth && (
        <NumberField
          label={`${growthYears}-year growth at least (%)`}
          field="cagrMin"
          filters={filters}
          onChange={change}
        />
      )}
    </form>
  );
}

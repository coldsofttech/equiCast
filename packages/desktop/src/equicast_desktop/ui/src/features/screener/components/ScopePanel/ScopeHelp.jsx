import { growthLabel } from '../../helpers/scope.js';

/**
 * An expandable guide under the Save button that explains, in plain words, how the rules work.
 * @param {{ growthYears?: number }} props
 */
export function ScopeHelp({ growthYears = 1 }) {
  return (
    <details className="scope-help">
      <summary>How do rules work?</summary>
      <div className="scope-help-body">
        <h3>The basics</h3>
        <p>
          Each rule picks securities by one thing: a region, a type, an exchange, a sector, an
          industry or ticker symbols. Inside a rule, the values you add are alternatives, so "United
          Kingdom, Germany" means either one.
        </p>

        <h3>Rules add up</h3>
        <p>
          A security is included if it matches <strong>any</strong> rule. Adding a rule never
          removes anything; it only brings in more.
        </p>
        <p>For example, with these two rules:</p>
        <ul>
          <li>Rule 1: Region is United Kingdom or Germany</li>
          <li>Rule 2: Type is Indexes</li>
        </ul>
        <p>
          You get every security in the UK and Germany (stocks, ETFs, funds and so on) <em>plus</em>{' '}
          every index in the world. You do not get only the indexes of those two countries. To get
          just indexes, keep only the Type rule.
        </p>

        <h3>Everything or Selected</h3>
        <p>
          Everything includes all securities and ignores the rules. Selected uses only your rules.
          With no rules, nothing is included.
        </p>

        <h3>Only the largest by market cap</h3>
        <p>
          This keeps the biggest companies, funds and ETFs that your rules matched, up to the number
          you set. It does not remove indexes, currencies, futures or crypto, because they have no
          market cap. Tickers you type in a Ticker rule are always kept, however small.
        </p>

        <h3>What the scope changes</h3>
        <p>
          Prices, sizes and sectors are always downloaded for every security, so every tab and
          filter keeps working. The scope only chooses which securities also get their website,
          {growthLabel(growthYears)} growth and chart. Each takes one request, and the summary above
          tells you how many are new before you save.
        </p>

        <h3>Tips</h3>
        <ul>
          <li>Start with your own country, then add a rule for anything else you follow.</li>
          <li>Lower the number of largest securities to download less and finish sooner.</li>
          <li>
            Securities outside your scope still show in the Screener, just without that extra data.
          </li>
        </ul>
      </div>
    </details>
  );
}

import './ScopePanel.css';
import { Drawer } from '../../../../shared/components/Drawer/Drawer.jsx';
import { useScope } from '../../hooks/useScope.js';
import {
  DEFAULT_LIMIT,
  GROWTH_YEARS,
  SCOPE_FIELDS,
  growthLabel,
  saveLabel,
  summarize,
  summarizeScope,
} from '../../helpers/scope.js';
import { RefreshSettings } from './RefreshSettings.jsx';
import { ScopeHelp } from './ScopeHelp.jsx';
import { ScopeRuleCard } from './ScopeRuleCard.jsx';
import { ScopeSection } from './ScopeSection.jsx';

/**
 * The panel that opens from the gear on the Screener: which securities get their website,
 * growth and chart looked up, over the years chosen. Prices, sectors and sizes are always downloaded for all.
 * @param {{ onClose: () => void, onSaved: () => void, onStarted?: () => void }} props
 */
export function ScopePanel({ onClose, onSaved, onStarted = () => {} }) {
  const scope = useScope();
  const { draft, options, impact, error, saving } = scope;

  async function save() {
    if (await scope.save()) {
      onSaved();
      onClose();
    }
  }

  /** @param {string} field */
  const choicesOf = (field) => options?.fields.find((item) => item.field === field)?.values ?? [];

  return (
    <Drawer open title="Screener scope" onClose={onClose}>
      <ScopeSection title="Data refresh" hint="When and how fast">
        <RefreshSettings onStarted={onStarted} />
      </ScopeSection>
      {!draft ? (
        error ? (
          <p className="login-error" role="alert">
            {error}
          </p>
        ) : (
          <p className="muted" role="status">
            Loading…
          </p>
        )
      ) : (
        <div className="scope">
          <p className="muted">
            Prices, sizes and sectors are always downloaded for every security. The scope chooses
            which ones also get their website, {growthLabel(draft.growth_years)} growth and chart,
            which take one request each.
          </p>

          <ScopeSection title="Growth period" hint={`${growthLabel(draft.growth_years)} growth`}>
            <label className="scope-growth">
              Growth (years)
              <span className="login-field">
                <select
                  value={draft.growth_years}
                  onChange={(event) =>
                    scope.setGrowthYears(Number.parseInt(event.target.value, 10))
                  }
                >
                  {GROWTH_YEARS.map((years) => (
                    <option key={years} value={years}>
                      {years === 1 ? '1 year' : `${years} years`}
                    </option>
                  ))}
                </select>
              </span>
            </label>
            <p className="muted">
              How far back growth and price charts reach. A longer period downloads more history; a
              shorter one just trims what is kept.
            </p>
          </ScopeSection>

          <ScopeSection title="Which securities" hint={summarizeScope(draft)}>
            <fieldset className="scope-mode">
              <legend className="visually-hidden">Which securities</legend>
              <label>
                <input
                  type="radio"
                  name="scope-mode"
                  checked={draft.everything}
                  onChange={() => scope.setEverything(true)}
                />
                Everything
              </label>
              <label>
                <input
                  type="radio"
                  name="scope-mode"
                  checked={!draft.everything}
                  onChange={() => scope.setEverything(false)}
                />
                Selected
              </label>
            </fieldset>

            <fieldset className="scope-rules" disabled={draft.everything}>
              <legend className="visually-hidden">Rules</legend>
              <p className="muted scope-hint">A security is included if it matches any rule.</p>
              {draft.rules.length > 0 && (
                <ul className="scope-list">
                  {draft.rules.map((rule, index) => (
                    <ScopeRuleCard
                      key={rule.id}
                      rule={rule}
                      position={index + 1}
                      choices={choicesOf(rule.field)}
                      detailsReady={options?.details_ready ?? false}
                      onChange={(changes) => scope.updateRule(rule.id, changes)}
                      onRemove={() => scope.removeRule(rule.id)}
                    />
                  ))}
                </ul>
              )}
              <button
                type="button"
                className="button-outline"
                onClick={() => scope.addRule(SCOPE_FIELDS[0].field)}
              >
                Add a rule
              </button>

              <div className="scope-limit">
                <label>
                  <input
                    type="checkbox"
                    checked={draft.limit !== null}
                    onChange={(event) =>
                      scope.setLimit(event.target.checked ? DEFAULT_LIMIT : null)
                    }
                  />
                  Only the largest by market cap
                </label>
                {draft.limit !== null && (
                  <input
                    type="number"
                    min="1"
                    aria-label="How many to keep"
                    value={draft.limit}
                    onChange={(event) => {
                      const count = Number.parseInt(event.target.value, 10);
                      scope.setLimit(Number.isNaN(count) || count < 1 ? 1 : count);
                    }}
                  />
                )}
              </div>
            </fieldset>
          </ScopeSection>

          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}

          <div className="scope-footer">
            <p className="scope-summary" role="status">
              {summarize(impact)}
            </p>
            <div className="scope-actions">
              <button type="button" className="button-outline" onClick={onClose}>
                Cancel
              </button>
              <button type="button" className="button-primary" disabled={saving} onClick={save}>
                {saveLabel(impact)}
              </button>
            </div>
          </div>

          <ScopeHelp growthYears={draft.growth_years} />
        </div>
      )}
    </Drawer>
  );
}

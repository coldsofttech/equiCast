import './Settings.css';
import { useEffect, useRef, useState } from 'react';
import config from '../../../../config/config.js';
import { settingsOptions } from '../../../../api/settings/index.js';
import { updateSettings } from '../../../../api/users/index.js';
import { PageSizeSelect } from '../../components/PageSizeSelect/PageSizeSelect.jsx';
import { RiskViewSelect } from '../../components/RiskViewSelect/RiskViewSelect.jsx';
import { DashboardCard } from '../../components/DashboardCard/DashboardCard.jsx';
import { DisplayCard } from '../../components/DisplayCard/DisplayCard.jsx';
import { MarketCard } from '../../components/MarketCard/MarketCard.jsx';
import { Select } from '../../components/Select/Select.jsx';
import { CompactBar } from '../../../../shared/components/CompactBar/CompactBar.jsx';

// JSON arrays are typed string[][], so the pairs are asserted here.
const PROVIDERS = /** @type {Option[]} */ (config.settings.providers);

/** @typedef {[string, string]} Option */
/** @typedef {{ id: number, [key: string]: any }} User */

/**
 * Default currency, cost method and tax details, and market data choices.
 * @param {{ user: User, onSaved: (user: User) => void }} props
 */
export function Settings({ user, onSaved }) {
  const headingRef = useRef(null);
  const [currency, setCurrency] = useState(user.currency);
  const [transactionType, setTransactionType] = useState(user.transaction_type);
  const [taxResidency, setTaxResidency] = useState(user.tax_residency);
  const [incomeTaxBand, setIncomeTaxBand] = useState(user.income_tax_band);
  const [newsDays, setNewsDays] = useState(String(user.news_days ?? 30));
  const [defaultPeriod, setDefaultPeriod] = useState(
    user.default_period ?? config.settings.defaultPeriod,
  );
  const [riskView, setRiskView] = useState(user.risk_view ?? 'single');
  const [cardStyle, setCardStyle] = useState(user.holding_card_style ?? 'normal');
  const [accountSort, setAccountSort] = useState(user.dashboard_accounts_sort ?? 'value');
  const [pageSize, setPageSize] = useState(String(user.page_size ?? config.imports.pageSize));
  const [provider, setProvider] = useState(user.market_provider ?? PROVIDERS[0][0]);
  const [currencies, setCurrencies] = useState(/** @type {any[]} */ ([]));
  const [taxBands, setTaxBands] = useState(/** @type {any[]} */ ([]));
  const [transactionTypes, setTransactionTypes] = useState(/** @type {any[]} */ ([]));
  const [taxResidencies, setTaxResidencies] = useState(/** @type {any[]} */ ([]));
  const [newsWindows, setNewsWindows] = useState(/** @type {any[]} */ ([]));
  const [periods, setPeriods] = useState(/** @type {any[]} */ ([]));
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    settingsOptions()
      .then((options) => {
        setCurrencies(options.currencies);
        setTaxBands(options.income_tax_bands);
        setTransactionTypes(options.transaction_types);
        setTaxResidencies(options.tax_residencies);
        setNewsWindows(options.news_days);
        setPeriods(options.price_periods);
      })
      .catch((err) => setError(err instanceof Error ? err.message : String(err)));
  }, []);

  /** @type {Option[]} */
  const currencyOptions = currencies.length
    ? currencies.map(({ code, name, symbol }) => [code, `${symbol} ${code} — ${name}`])
    : [[currency, currency]];

  /**
   * @param {any[]} items
   * @param {string} current
   * @returns {Option[]}
   */
  const choiceOptions = (items, current) =>
    items.length ? items.map(({ code, name }) => [code, name]) : [[current, current]];

  /** @type {Option[]} */
  const newsOptions = newsWindows.length
    ? newsWindows.map(({ days, name }) => [String(days), name])
    : [[newsDays, newsDays]];

  /** @type {Option[]} */
  const taxBandOptions = taxBands.length
    ? taxBands.map(({ code, name, rate }) => [code, `${name} (${rate}%)`])
    : [[incomeTaxBand, incomeTaxBand]];

  /** @param {(value: string) => void} setter */
  const edit =
    (setter) =>
    (/** @type {import('react').ChangeEvent<HTMLSelectElement | HTMLInputElement>} */ event) => {
      setter(event.target.value);
      setSaved(false);
    };

  /** @param {import('react').FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setSaved(false);
    setBusy(true);
    try {
      const updated = await updateSettings({
        currency,
        transaction_type: transactionType,
        tax_residency: taxResidency,
        income_tax_band: incomeTaxBand,
        news_days: Number(newsDays),
        default_period: defaultPeriod,
        market_provider: provider,
        risk_view: riskView,
        page_size: Number(pageSize),
        holding_card_style: cardStyle,
        dashboard_accounts_sort: accountSort,
      });
      onSaved(updated);
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="profile" aria-labelledby="settings-title">
      <CompactBar headingRef={headingRef} name="Settings" />
      <h2 id="settings-title" className="eyebrow">
        Settings
      </h2>
      <h1 ref={headingRef} className="page-title">
        Your settings
      </h1>
      <p className="muted">Choose how equiCast shows and works out your numbers.</p>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="settings-layout">
        <form className="settings-main" onSubmit={submit}>
          <div className="settings-pair">
            <div className="profile-card" role="group" aria-labelledby="general-title">
              <h3 id="general-title" className="settings-danger-title">
                General
              </h3>
              <Select
                label="Default currency"
                value={currency}
                options={currencyOptions}
                onChange={edit(setCurrency)}
              />
              <Select
                label="Transaction type"
                value={transactionType}
                options={choiceOptions(transactionTypes, transactionType)}
                onChange={edit(setTransactionType)}
              />
              <div className="profile-row">
                <Select
                  label="Tax residency"
                  value={taxResidency}
                  options={choiceOptions(taxResidencies, taxResidency)}
                  onChange={edit(setTaxResidency)}
                />
                <Select
                  label="Income tax band"
                  value={incomeTaxBand}
                  options={taxBandOptions}
                  onChange={edit(setIncomeTaxBand)}
                />
              </div>
              <RiskViewSelect value={riskView} onChange={edit(setRiskView)} />
              <PageSizeSelect value={pageSize} onChange={edit(setPageSize)} />
            </div>

            <div className="settings-column">
              <MarketCard
                provider={provider}
                providers={PROVIDERS}
                newsDays={newsDays}
                newsOptions={newsOptions}
                defaultPeriod={defaultPeriod}
                periodOptions={choiceOptions(periods, defaultPeriod)}
                edit={edit}
                setProvider={setProvider}
                setNewsDays={setNewsDays}
                setDefaultPeriod={setDefaultPeriod}
              />
              <DisplayCard holdingCardStyle={cardStyle} onChange={edit(setCardStyle)} />
              <DashboardCard accountSort={accountSort} onChange={edit(setAccountSort)} />
            </div>
          </div>
          <div className="profile-actions">
            <button type="submit" className="login-submit profile-save" disabled={busy}>
              Save changes
            </button>
            {saved && (
              <p className="profile-saved" role="status">
                Saved
              </p>
            )}
          </div>
        </form>
      </div>
    </section>
  );
}

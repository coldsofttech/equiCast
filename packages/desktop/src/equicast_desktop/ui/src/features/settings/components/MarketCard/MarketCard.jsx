import { Select } from '../Select/Select.jsx';

/** @typedef {[string, string]} Option */

/**
 * The Market data card: provider, news window and default prices series.
 * @param {{
 *   provider: string, providers: Option[],
 *   newsDays: string, newsOptions: Option[],
 *   defaultPeriod: string, periodOptions: Option[],
 *   edit: (setter: (value: string) => void) => import('react').ChangeEventHandler,
 *   setProvider: (value: string) => void,
 *   setNewsDays: (value: string) => void,
 *   setDefaultPeriod: (value: string) => void,
 * }} props
 */
export function MarketCard({
  provider,
  providers,
  newsDays,
  newsOptions,
  defaultPeriod,
  periodOptions,
  edit,
  setProvider,
  setNewsDays,
  setDefaultPeriod,
}) {
  return (
    <div className="profile-card" role="group" aria-labelledby="market-title">
      <h3 id="market-title" className="settings-danger-title">
        Market data
      </h3>
      <Select
        label="Provider"
        value={provider}
        options={providers}
        onChange={edit(setProvider)}
        disabled={providers.length === 1}
      />
      <Select
        label="News shown on holdings"
        value={newsDays}
        options={newsOptions}
        onChange={edit(setNewsDays)}
      />
      <Select
        label="Default prices series"
        value={defaultPeriod}
        options={periodOptions}
        onChange={edit(setDefaultPeriod)}
      />
    </div>
  );
}

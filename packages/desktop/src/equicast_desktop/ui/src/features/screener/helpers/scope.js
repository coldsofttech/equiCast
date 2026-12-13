import config from '../../../config/config.json';
import { REGIONS, TYPES, exchangeLabel } from './screenerFilters.js';

/** The fields a rule can match on, in the order the picker lists them. */
export const SCOPE_FIELDS = config.screener.scope.fields;

/** How many of what the rules match are kept when the limit is switched on. */
export const DEFAULT_LIMIT = config.screener.scope.defaultLimit;

/** @param {string} field */
export function fieldInfo(field) {
  return SCOPE_FIELDS.find((item) => item.field === field) ?? SCOPE_FIELDS[0];
}

/**
 * A value as a chip shows it: a region by its name, a type by its tab, an exchange by its name.
 * @param {string} field
 * @param {string} value
 */
export function valueLabel(field, value) {
  if (field === 'region') {
    // eslint-disable-next-line security/detect-object-injection -- a missing code falls back to the code itself
    return REGIONS[value] ?? value.toUpperCase();
  }
  if (field === 'type') return TYPES.find((item) => item.code === value)?.label ?? value;
  if (field === 'exchange') return exchangeLabel(value);
  return value;
}

export const GROWTH_YEARS = Array.from({ length: 10 }, (_, index) => index + 1);

/** @param {number} years */
export const growthLabel = (years) => (years === 1 ? 'one-year' : `${years}-year`);

/**
 * The scope as the API takes it: rules with nothing chosen are left out.
 * @param {{everything: boolean, rules: {field: string, values: string[]}[], limit: number | null, growth_years: number}} draft
 */
export function toRequest(draft) {
  return {
    everything: draft.everything,
    rules: draft.rules
      .filter((rule) => rule.values.length > 0)
      .map(({ field, values }) => ({ field, values })),
    limit: draft.limit,
    growth_years: draft.growth_years,
  };
}

/**
 * How long a download takes, rounded the way a person says it.
 * @param {number} seconds
 */
export function describeDuration(seconds) {
  if (seconds < 60) return 'under a minute';
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

/**
 * What the summary line says about the scope, for example "4,200 of 29,663 securities".
 * @param {{in_scope: number, total: number, to_download: number, seconds: number} | null} impact
 */
export function summarize(impact) {
  if (!impact) return 'Counting…';
  const covered = `${impact.in_scope.toLocaleString()} of ${impact.total.toLocaleString()} securities`;
  if (impact.to_download === 0) return `${covered} · nothing new to download`;
  return `${covered} · about ${describeDuration(impact.seconds)} first download`;
}

/**
 * A few words on which securities a draft picks, for a collapsed section.
 * @param {{everything: boolean, rules: {values: string[]}[]}} draft
 */
export function summarizeScope(draft) {
  if (draft.everything) return 'Everything';
  const rules = draft.rules.filter((rule) => rule.values.length > 0).length;
  return rules === 1 ? '1 rule' : `${rules} rules`;
}

/**
 * What the save button says it does.
 * @param {{to_download: number} | null} impact
 */
export function saveLabel(impact) {
  if (!impact || impact.to_download === 0) return 'Save';
  const count = impact.to_download.toLocaleString();
  return `Save and download ${count} new ${impact.to_download === 1 ? 'security' : 'securities'}`;
}

/**
 * The user's settings with the Screener list choice changed, as the settings route wants them.
 * @param {Record<string, any>} user
 * @param {boolean} showAll Whether securities outside the scope are listed too.
 */
export function settingsWith(user, showAll) {
  return {
    currency: user.currency,
    transaction_type: user.transaction_type,
    tax_residency: user.tax_residency,
    income_tax_band: user.income_tax_band,
    news_days: user.news_days ?? 30,
    market_provider: user.market_provider ?? 'yahoo_finance',
    live_refresh_minutes: user.live_refresh_minutes ?? 5,
    default_period: user.default_period ?? 'MAX',
    screener_show_all: showAll,
  };
}

/**
 * The label of the switch that also lists securities outside the scope.
 * @param {number} ready Securities with figures.
 */
export function showAllLabel(ready) {
  return `Show all ${ready.toLocaleString()} (price only)`;
}

/**
 * Whether the scope hides some securities: some, but not all, of those with figures are in it.
 * @param {{ready?: number, in_scope?: number} | null} status
 */
export function hidesSome(status) {
  if (!status) return false;
  const { ready = 0, in_scope: inScope = 0 } = status;
  return inScope > 0 && inScope < ready;
}

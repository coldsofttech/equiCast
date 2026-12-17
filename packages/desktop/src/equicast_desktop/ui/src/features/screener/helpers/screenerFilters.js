import config from '../../../config/config.js';
import regions from '../../../config/regions.json';
import exchanges from '../../../config/exchanges.json';
import marketCaps from '../../../config/market-caps.json';
import presets from '../../../config/presets.json';
import futuresCategories from '../../../config/futures-categories.json';
import { formatSize } from '../../../utils/format.js';
import { defaultPageSize } from '../../../utils/pageSize.js';

/** What can be screened: the API's type, its tab label and what its filters and columns include. */
export const TYPES = config.screener.types;

/** @param {string} code */
export function typeInfo(code) {
  return TYPES.find((item) => item.code === code) ?? TYPES[0];
}

/** Every filter cleared; `duplicates` is 'true' to also list a company on each exchange it is listed on. */
export const EMPTY_FILTERS = config.screener.emptyFilters;

/** @type {Record<string, string>} */
export const REGIONS = regions;

/**
 * The exchanges people know by name; any other shows the vendor's code.
 * @type {Record<string, string>}
 */
export const EXCHANGE_NAMES = exchanges;

/**
 * An exchange as the filter shows it: its name where it has one, and its code.
 * @param {string} code
 */
export function exchangeLabel(code) {
  // eslint-disable-next-line security/detect-object-injection -- a missing code just falls back to the code itself
  const name = EXCHANGE_NAMES[code];
  return name ? `${name} (${code})` : code;
}

/** The currencies a pair can be filtered by. */
export const CURRENCIES = config.screener.currencies;

/** Sizes in US dollars; funds and companies are both measured this way. */
export const MARKET_CAPS = marketCaps;

/** @type {Record<string, string>} */
export const SORTS = config.screener.sorts;

/**
 * How each type is ordered until the user clicks a column: by size where it has one.
 * @param {string} type
 */
export function defaultSort(type) {
  const { sized, unsized } = config.screener.defaultSorts;
  return { ...(typeInfo(type).cap ? sized : unsized) };
}

/** The kinds of future, each with the symbols in it. */
export const FUTURE_CATEGORIES = futuresCategories.map(({ name, chip, symbols }) => ({
  name,
  chip: Boolean(chip),
  symbols: symbols.join(','),
}));

/**
 * The category a list of symbols is, if it is one of them.
 * @param {string} symbols
 */
export function categoryOf(symbols) {
  return FUTURE_CATEGORIES.find((item) => item.symbols === symbols)?.name;
}

/** Starting points: each is a set of filters plus how to order what they find. */
export const PRESETS = [
  ...presets,
  ...FUTURE_CATEGORIES.filter((item) => item.chip).map((item) => ({
    id: `future-${item.name.toLowerCase()}`,
    label: item.name,
    types: ['FUTURE'],
    filters: { symbols: item.symbols },
    sort: { key: 'change', ascending: false },
  })),
];

/** @type {Record<string, string>} */
const CHIP_LABELS = config.screener.chipLabels;

/**
 * @param {string} field
 * @param {string} [value]
 */
function chipLabel(field, value = '', years = 1) {
  // eslint-disable-next-line security/detect-object-injection -- `field` is always a literal key of chipLabels
  return CHIP_LABELS[field].replace('{value}', value).replace('{years}', String(years));
}

/**
 * The chips that describe the filters in force, each with how to clear it.
 * @param {Record<string, string>} filters
 * @param {number} [growthYears] The years the growth filter is measured over.
 */
export function activeChips(filters, growthYears = 1) {
  /** @type {{ field: string, label: string }[]} */
  const chips = [];
  /**
   * @param {string} field
   * @param {string} label
   */
  const add = (field, label) => chips.push({ field, label });
  if (filters.text) add('text', chipLabel('text', filters.text));
  if (filters.symbols) add('symbols', categoryOf(filters.symbols) ?? chipLabel('symbols'));
  if (filters.region) add('region', REGIONS[filters.region] ?? filters.region);
  if (filters.exchange) add('exchange', exchangeLabel(filters.exchange));
  if (filters.sector) add('sector', filters.sector);
  if (filters.industry) add('industry', filters.industry);
  if (filters.duplicates) add('duplicates', chipLabel('duplicates'));
  if (filters.marketCapMin) {
    const size = MARKET_CAPS.find((item) => item.value === filters.marketCapMin);
    add(
      'marketCapMin',
      size ? size.label : chipLabel('marketCapMin', formatSize(Number(filters.marketCapMin))),
    );
  }
  if (filters.marketCapMax) {
    add('marketCapMax', chipLabel('marketCapMax', formatSize(Number(filters.marketCapMax))));
  }
  if (filters.baseCurrency) add('baseCurrency', chipLabel('baseCurrency', filters.baseCurrency));
  if (filters.quoteCurrency) {
    add('quoteCurrency', chipLabel('quoteCurrency', filters.quoteCurrency));
  }
  if (filters.volumeMin) add('volumeMin', chipLabel('volumeMin', filters.volumeMin));
  if (filters.volume24hMin) add('volume24hMin', chipLabel('volume24hMin', filters.volume24hMin));
  if (filters.supplyMin) add('supplyMin', chipLabel('supplyMin', filters.supplyMin));
  if (filters.expiresWithin) {
    add('expiresWithin', chipLabel('expiresWithin', filters.expiresWithin));
  }
  if (filters.openInterestMin) {
    add('openInterestMin', chipLabel('openInterestMin', filters.openInterestMin));
  }
  if (filters.priceMin) add('priceMin', chipLabel('priceMin', filters.priceMin));
  if (filters.priceMax) add('priceMax', chipLabel('priceMax', filters.priceMax));
  if (filters.peMax) add('peMax', chipLabel('peMax', filters.peMax));
  if (filters.yieldMin) add('yieldMin', chipLabel('yieldMin', filters.yieldMin));
  if (filters.cagrMin) add('cagrMin', chipLabel('cagrMin', filters.cagrMin, growthYears));
  if (filters.betaMax) add('betaMax', chipLabel('betaMax', filters.betaMax));
  if (filters.volatilityMax) {
    add('volatilityMax', chipLabel('volatilityMax', filters.volatilityMax));
  }
  if (filters.expenseMax) add('expenseMax', chipLabel('expenseMax', filters.expenseMax));
  if (filters.fundFamily) add('fundFamily', filters.fundFamily);
  if (filters.fundCategory) add('fundCategory', filters.fundCategory);
  if (filters.fundAge) add('fundAge', chipLabel('fundAge', filters.fundAge));
  if (filters.changeMin) add('changeMin', chipLabel('changeMin', filters.changeMin));
  if (filters.changeMax) add('changeMax', chipLabel('changeMax', filters.changeMax));
  return chips;
}

const PARAMS = new Map(Object.entries(config.screener.params));

/**
 * The filters a type has; the others are left out of the request.
 * @param {string} field
 * @param {(typeof TYPES)[number]} info
 */
function appliesTo(field, info) {
  if (field === 'region') return Boolean(info.region);
  if (field === 'exchange') return Boolean(info.exchange);
  if (field === 'duplicates' || field === 'sector' || field === 'industry') {
    return Boolean(info.valuation);
  }
  if (field === 'priceMin' || field === 'priceMax') return !info.noPrice;
  if (field === 'marketCapMin' || field === 'marketCapMax') return Boolean(info.cap);
  if (field === 'baseCurrency' || field === 'quoteCurrency') return Boolean(info.pair);
  if (field === 'volumeMin') return Boolean(info.volume);
  if (field === 'volume24hMin' || field === 'supplyMin') return Boolean(info.coins);
  if (field === 'expiresWithin' || field === 'openInterestMin') return Boolean(info.contracts);
  if (field === 'peMax') return Boolean(info.pe);
  if (field === 'yieldMin') return Boolean(info.dividend);
  if (field === 'cagrMin') return Boolean(info.growth);
  if (field === 'betaMax') return Boolean(info.beta);
  if (field === 'volatilityMax') return Boolean(info.volatility);
  if (
    field === 'expenseMax' ||
    field === 'fundFamily' ||
    field === 'fundCategory' ||
    field === 'fundAge'
  ) {
    return Boolean(info.fund);
  }
  return true;
}

/**
 * The query string for the screener API.
 * @param {Record<string, string>} filters
 * @param {{ key: string, ascending: boolean }} sort
 * @param {number} page
 * @param {boolean} [inScopeOnly] List only the securities in the user's scope.
 */
export function toParams(filters, sort, page, inScopeOnly = false) {
  const info = typeInfo(filters.type);
  const params = new URLSearchParams({
    type: filters.type,
    sort: sort.key,
    ascending: String(sort.ascending),
    offset: String(page * defaultPageSize()),
    size: String(defaultPageSize()),
  });
  if (inScopeOnly) params.set('in_scope', 'true');
  for (const [field, value] of Object.entries(filters)) {
    const name = PARAMS.get(field);
    if (!name || value === '' || !appliesTo(field, info)) continue;
    params.set(name, value);
  }
  return params;
}

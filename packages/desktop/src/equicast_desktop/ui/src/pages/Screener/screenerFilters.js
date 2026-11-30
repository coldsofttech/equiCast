export const PAGE_SIZE = 25;

/** What can be screened: the API's type, its tab label and what its filters and columns include. */
export const TYPES = [
  {
    code: 'EQUITY',
    label: 'Stocks',
    cap: 'Market cap',
    valuation: true,
    region: true,
    exchange: true,
  },
  { code: 'ETF', label: 'ETFs', cap: 'Fund size', region: true, exchange: true },
  { code: 'MUTUALFUND', label: 'Funds', cap: 'Fund size', region: true, exchange: true },
  { code: 'INDEX', label: 'Indexes', region: true },
  { code: 'CURRENCY', label: 'Currencies' },
  { code: 'FUTURE', label: 'Futures', region: true },
  { code: 'CRYPTOCURRENCY', label: 'Crypto', cap: 'Market cap' },
];

export function typeInfo(code) {
  return TYPES.find((item) => item.code === code) ?? TYPES[0];
}

export const EMPTY_FILTERS = {
  type: 'EQUITY',
  text: '',
  region: '',
  exchange: '',
  sector: '',
  industry: '',
  // 'true' to also list a company on every exchange it is listed on.
  duplicates: '',
  marketCapMin: '',
  priceMin: '',
  priceMax: '',
  peMax: '',
  yieldMin: '',
  cagrMin: '',
  changeMin: '',
  changeMax: '',
};

export const REGIONS = {
  us: 'United States',
  eu: 'Europe (pan-European)',
  gb: 'United Kingdom',
  ca: 'Canada',
  de: 'Germany',
  fr: 'France',
  nl: 'Netherlands',
  ch: 'Switzerland',
  se: 'Sweden',
  no: 'Norway',
  dk: 'Denmark',
  fi: 'Finland',
  es: 'Spain',
  it: 'Italy',
  be: 'Belgium',
  at: 'Austria',
  ie: 'Ireland',
  pt: 'Portugal',
  jp: 'Japan',
  hk: 'Hong Kong',
  cn: 'China',
  in: 'India',
  au: 'Australia',
  nz: 'New Zealand',
  kr: 'South Korea',
  tw: 'Taiwan',
  sg: 'Singapore',
  my: 'Malaysia',
  id: 'Indonesia',
  th: 'Thailand',
  ph: 'Philippines',
  vn: 'Vietnam',
  br: 'Brazil',
  mx: 'Mexico',
  ar: 'Argentina',
  cl: 'Chile',
  co: 'Colombia',
  il: 'Israel',
  sa: 'Saudi Arabia',
  ae: 'United Arab Emirates',
  za: 'South Africa',
  tr: 'Türkiye',
};

/** The exchanges people know by name; any other shows the vendor's code. */
export const EXCHANGE_NAMES = {
  NMS: 'Nasdaq Global Select',
  NGM: 'Nasdaq Global Market',
  NCM: 'Nasdaq Capital Market',
  NAS: 'Nasdaq (funds)',
  NYQ: 'NYSE',
  ASE: 'NYSE American',
  PCX: 'NYSE Arca',
  BTS: 'Cboe BZX',
  LSE: 'London',
  GER: 'Xetra',
  FRA: 'Frankfurt',
  PAR: 'Paris',
  AMS: 'Amsterdam',
  MIL: 'Milan',
  MCE: 'Madrid',
  EBS: 'Swiss Exchange',
  STO: 'Stockholm',
  OSL: 'Oslo',
  CPH: 'Copenhagen',
  HEL: 'Helsinki',
  BRU: 'Brussels',
  VIE: 'Vienna',
  ISE: 'Dublin',
  LIS: 'Lisbon',
  TOR: 'Toronto',
  JPX: 'Tokyo',
  HKG: 'Hong Kong',
  SHH: 'Shanghai',
  SHZ: 'Shenzhen',
  NSI: 'NSE India',
  ASX: 'Australia',
  KSC: 'Korea (KOSPI)',
  KOE: 'Korea (KOSDAQ)',
  TAI: 'Taiwan',
  TWO: 'Taipei (OTC)',
  SES: 'Singapore',
  SAO: 'São Paulo',
  MEX: 'Mexico',
  JNB: 'Johannesburg',
  IST: 'Istanbul',
  TLV: 'Tel Aviv',
  SAU: 'Saudi (Tadawul)',
};

/** An exchange as the filter shows it: its name where it has one, and its code. */
export function exchangeLabel(code) {
  const name = EXCHANGE_NAMES[code];
  return name ? `${name} (${code})` : code;
}

/** Sizes in US dollars; funds and companies are both measured this way. */
export const MARKET_CAPS = [
  { value: '', label: 'Any size' },
  { value: '50000000', label: '$50M and over' },
  { value: '300000000', label: '$300M and over' },
  { value: '2000000000', label: '$2B and over' },
  { value: '10000000000', label: '$10B and over' },
  { value: '200000000000', label: '$200B and over' },
];

export const SORTS = {
  market_cap: 'Size',
  price: 'Price',
  change: 'Day change',
  cagr: '1-year growth',
  symbol: 'Ticker',
  name: 'Name',
};

/** How each type is ordered until the user clicks a column: by size where it has one. */
export function defaultSort(type) {
  return typeInfo(type).cap
    ? { key: 'market_cap', ascending: false }
    : { key: 'symbol', ascending: true };
}

/** Starting points: each is a set of filters plus how to order what they find. */
export const PRESETS = [
  {
    id: 'movers',
    label: 'Top movers',
    types: ['EQUITY', 'ETF', 'MUTUALFUND', 'INDEX', 'CURRENCY', 'FUTURE', 'CRYPTOCURRENCY'],
    filters: {},
    sort: { key: 'change', ascending: false },
  },
  {
    id: 'losers',
    label: 'Biggest drops',
    types: ['EQUITY', 'ETF', 'MUTUALFUND', 'INDEX', 'CURRENCY', 'FUTURE', 'CRYPTOCURRENCY'],
    filters: {},
    sort: { key: 'change', ascending: true },
  },
  {
    id: 'large',
    label: 'Large caps',
    types: ['EQUITY'],
    filters: { marketCapMin: '200000000000' },
    sort: { key: 'market_cap', ascending: false },
  },
  {
    id: 'dividend',
    label: 'High dividend',
    types: ['EQUITY'],
    filters: { marketCapMin: '2000000000', yieldMin: '4' },
    sort: { key: 'market_cap', ascending: false },
  },
  {
    id: 'value',
    label: 'Low P/E',
    types: ['EQUITY'],
    filters: { marketCapMin: '2000000000', peMax: '15' },
    sort: { key: 'market_cap', ascending: false },
  },
];

const compactNumber = new Intl.NumberFormat(undefined, {
  notation: 'compact',
  maximumFractionDigits: 1,
});

const compactDollars = new Intl.NumberFormat(undefined, {
  style: 'currency',
  currency: 'USD',
  notation: 'compact',
  maximumFractionDigits: 1,
});

/** The chips that describe the filters in force, each with how to clear it. */
export function activeChips(filters) {
  const chips = [];
  const add = (field, label) => chips.push({ field, label });
  if (filters.text) add('text', `“${filters.text}”`);
  if (filters.region) add('region', REGIONS[filters.region] ?? filters.region);
  if (filters.exchange) add('exchange', exchangeLabel(filters.exchange));
  if (filters.sector) add('sector', filters.sector);
  if (filters.industry) add('industry', filters.industry);
  if (filters.duplicates) add('duplicates', 'Including other exchanges');
  if (filters.marketCapMin) {
    const size = MARKET_CAPS.find((item) => item.value === filters.marketCapMin);
    add(
      'marketCapMin',
      size ? size.label : `Size ≥ ${compactDollars.format(Number(filters.marketCapMin))}`,
    );
  }
  if (filters.priceMin) add('priceMin', `Price ≥ ${filters.priceMin}`);
  if (filters.priceMax) add('priceMax', `Price ≤ ${filters.priceMax}`);
  if (filters.peMax) add('peMax', `P/E ≤ ${filters.peMax}`);
  if (filters.yieldMin) add('yieldMin', `Yield ≥ ${filters.yieldMin}%`);
  if (filters.cagrMin) add('cagrMin', `1-year growth ≥ ${filters.cagrMin}%`);
  if (filters.changeMin) add('changeMin', `Day change ≥ ${filters.changeMin}%`);
  if (filters.changeMax) add('changeMax', `Day change ≤ ${filters.changeMax}%`);
  return chips;
}

const PARAMS = new Map([
  ['text', 'q'],
  ['region', 'region'],
  ['exchange', 'exchange'],
  ['sector', 'sector'],
  ['industry', 'industry'],
  ['duplicates', 'include_duplicates'],
  ['marketCapMin', 'market_cap_min'],
  ['priceMin', 'price_min'],
  ['priceMax', 'price_max'],
  ['peMax', 'pe_max'],
  ['yieldMin', 'dividend_yield_min'],
  ['cagrMin', 'cagr_min'],
  ['changeMin', 'change_min'],
  ['changeMax', 'change_max'],
]);

/** The filters a type has; the others are left out of the request. */
function appliesTo(field, info) {
  if (field === 'region') return Boolean(info.region);
  if (field === 'exchange') return Boolean(info.exchange);
  if (field === 'duplicates' || field === 'sector' || field === 'industry') {
    return Boolean(info.valuation);
  }
  if (field === 'marketCapMin') return Boolean(info.cap);
  if (field === 'peMax' || field === 'yieldMin' || field === 'cagrMin') return Boolean(info.valuation);
  return true;
}

/** The query string for the screener API. */
export function toParams(filters, sort, page) {
  const info = typeInfo(filters.type);
  const params = new URLSearchParams({
    type: filters.type,
    sort: sort.key,
    ascending: String(sort.ascending),
    offset: String(page * PAGE_SIZE),
    size: String(PAGE_SIZE),
  });
  for (const [field, value] of Object.entries(filters)) {
    const name = PARAMS.get(field);
    if (!name || value === '' || !appliesTo(field, info)) continue;
    params.set(name, value);
  }
  return params;
}

// Quoted in a hundredth of the currency (pence, for example), which a currency symbol would misstate.
const MINOR_UNITS = new Set(['GBp', 'GBX', 'ZAc', 'ILA', 'KWF']);

/** A price in the currency it is quoted in; pence and the like, and unknown codes, show the code. */
export function formatPrice(price, currency) {
  if (price == null) return '—';
  if (MINOR_UNITS.has(currency)) return `${price.toFixed(2)} ${currency}`;
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: currency || 'USD',
      maximumFractionDigits: price < 1 ? 4 : 2,
    }).format(price);
  } catch {
    return `${price.toFixed(2)} ${currency}`;
  }
}

/** A size in US dollars, shortened: $2.4T, $85.3B. */
export function formatSize(value) {
  return value == null ? '—' : compactDollars.format(value);
}

export function formatCompact(value) {
  return value == null ? '—' : compactNumber.format(value);
}

/**
 * What an instrument can be compared against on the price chart, by the type of the instrument
 * being charted and the type of the one it is compared with. A type left out of a row is offered,
 * as is any type of an instrument the table has no row for.
 */
export const REQUIRED = 'required';
export const OPTIONAL = 'optional';
export const NOT_REQUIRED = 'not required';

/** @type {Record<string, Record<string, string>>} */
const COMPARISONS = {
  etf: {
    etf: REQUIRED,
    index: REQUIRED,
    equity: OPTIONAL,
    mutualfund: OPTIONAL,
    future: OPTIONAL,
    cryptocurrency: OPTIONAL,
    currency: NOT_REQUIRED,
  },
  mutualfund: {
    mutualfund: REQUIRED,
    etf: REQUIRED,
    index: REQUIRED,
    equity: OPTIONAL,
    future: OPTIONAL,
    cryptocurrency: OPTIONAL,
    currency: NOT_REQUIRED,
  },
  index: {
    index: REQUIRED,
    etf: OPTIONAL,
    equity: OPTIONAL,
    mutualfund: OPTIONAL,
    future: OPTIONAL,
    cryptocurrency: OPTIONAL,
    currency: NOT_REQUIRED,
  },
  future: {
    future: REQUIRED,
    index: OPTIONAL,
    etf: OPTIONAL,
    equity: OPTIONAL,
    mutualfund: NOT_REQUIRED,
    cryptocurrency: OPTIONAL,
    currency: NOT_REQUIRED,
  },
  currency: {
    currency: REQUIRED,
    index: OPTIONAL,
    future: OPTIONAL,
    etf: OPTIONAL,
    cryptocurrency: OPTIONAL,
    equity: NOT_REQUIRED,
    mutualfund: NOT_REQUIRED,
  },
  cryptocurrency: {
    cryptocurrency: REQUIRED,
    currency: OPTIONAL,
    equity: OPTIONAL,
    etf: OPTIONAL,
    future: OPTIONAL,
    index: OPTIONAL,
    mutualfund: NOT_REQUIRED,
  },
};

// Yahoo spells the same type differently, e.g. ``MUTUALFUND`` and ``Mutual Fund``.
/** @param {string | null | undefined} type */
export const normalise = (type) => (type || '').toLowerCase().replace(/[^a-z]/g, '');

/**
 * Whether comparing the two needs Pro: an index against anything that is not one.
 *
 * @param {string | null | undefined} subjectType
 * @param {string | null | undefined} candidateType
 */
export const needsBenchmark = (subjectType, candidateType) =>
  normalise(candidateType) === 'index' && normalise(subjectType) !== 'index';

/**
 * How relevant `candidateType` is to compare `subjectType` against.
 *
 * @param {string | null | undefined} subjectType
 * @param {string | null | undefined} candidateType
 */
export function relevance(subjectType, candidateType) {
  return COMPARISONS[normalise(subjectType)]?.[normalise(candidateType)] ?? OPTIONAL;
}

/**
 * The results worth comparing against, the required ones first, in their own order otherwise.
 *
 * @template {{ instrument_type?: string | null }} T
 * @param {string | null | undefined} subjectType
 * @param {T[]} results
 * @returns {T[]}
 */
export function comparable(subjectType, results) {
  /** @param {T} item */
  const of = (item) => relevance(subjectType, item.instrument_type);
  const kept = results.filter((item) => of(item) !== NOT_REQUIRED);
  return kept.sort((a, b) => (of(a) === REQUIRED ? 0 : 1) - (of(b) === REQUIRED ? 0 : 1));
}

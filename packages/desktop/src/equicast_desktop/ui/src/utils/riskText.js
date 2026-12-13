/** What decided a level, or why there is none, by the API's reason code. */
const REASONS = new Map(
  Object.entries({
    volatility: 'Set by how much the price has moved (volatility).',
    drawdown: 'Raised because of how far the price has fallen from a peak (drawdown).',
    anchor: 'The measured level was outside the range for this type, so it was moved into it.',
    typical: 'Too little history to measure, so the usual level for this type is shown.',
    fixed: 'This type of instrument always has the same level.',
    no_history: 'There is no price history to measure.',
    limited_history: 'There is too little price history to measure.',
  }),
);

/** @param {string} reason */
export const riskReason = (reason) => REASONS.get(reason) ?? 'Worked out from past prices.';

const UNRATED = new Map(
  Object.entries({
    no_history: 'No price history.',
    limited_history: 'Too little price history.',
    no_price: 'No price.',
    no_exchange_rate: 'No exchange rate.',
  }),
);

/** @param {string} reason */
export const unratedReason = (reason) => UNRATED.get(reason) ?? 'Could not be measured.';

/** @param {string} day An ISO date. */
export const dayText = (day) =>
  new Date(day).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });

/**
 * The levels allowed for an instrument's kind, or an empty string when the kind is unknown.
 *
 * @param {import('../shared/components/RiskDetails/RiskDetails.jsx').Risk} risk
 */
export function typeRange({ type_label: label, lowest_level: low, highest_level: high }) {
  if (!label) return '';
  if (low == null || high == null) return 'This type has no set range: only measurement counts.';
  return low === high ? `${label}: always level ${low}.` : `${label}: levels ${low} to ${high}.`;
}

/** @param {string} day An ISO date. */
const month = (day) =>
  new Date(day).toLocaleDateString(undefined, {
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });

/** @param {{ start: string, end: string }} window */
export const windowText = ({ start, end }) => `${month(start)} to ${month(end)}`;

// How goals are named and their figures written, shared by every place that shows them.
import config from '../config/config.json';

const { mask } = config.format;
const currencyDisplay = /** @type {'narrowSymbol'} */ (config.format.currencyDisplay);

/** @typedef {{ account_id: number | null, pie_id: number | null, share_type: 'percent' | 'amount',
 *   share_value: number, name: string, pie_account_id: number | null, value: number,
 *   over_allocated: boolean }} GoalSource */
/** @typedef {{ id: number, name: string, purpose: string, custom_purpose: string,
 *   description: string, icon: string | null, target_amount: number, target_date: string | null,
 *   status: 'active' | 'achieved' | 'archived', achieved_at: string | null, position: number,
 *   currency: string, current_value: number, percent: number, remaining: number, over: number,
 *   days_left: number | null, unpriced_count: number, sources: GoalSource[] }} Goal */

export const PURPOSES = config.goals.purposes;

export const STATUS_LABELS = { active: 'Active', achieved: 'Achieved', archived: 'Archived' };

/** @param {{ purpose: string, custom_purpose?: string }} goal */
export const purposeLabel = ({ purpose, custom_purpose: custom }) =>
  (purpose === 'other' && custom) ||
  (PURPOSES.find(({ value }) => value === purpose)?.label ?? purpose);

/** @param {number} amount @param {string} currency @param {boolean} [hidden] */
export const goalMoney = (amount, currency, hidden = false) =>
  hidden
    ? mask
    : new Intl.NumberFormat(undefined, { style: 'currency', currency, currencyDisplay }).format(
        amount,
      );

/** @param {string | null} date As YYYY-MM-DD. */
export const goalDate = (date) =>
  date
    ? new Date(`${date}T00:00:00`).toLocaleDateString(undefined, { dateStyle: 'medium' })
    : 'No target date';

/** @param {number | null} days */
export const daysText = (days) => {
  if (days === null) return '—';
  if (days === 0) return 'Today';
  const count = Math.abs(days);
  return `${count} ${count === 1 ? 'day' : 'days'}${days < 0 ? ' ago' : ''}`;
};

/** @param {GoalSource} source */
export const sourcePath = ({ account_id: account, pie_id: pie, pie_account_id: owner }) => {
  const { accounts } = config.dock.routes;
  return pie === null ? `${accounts}/${account}` : `${accounts}/${owner}/pies/${pie}`;
};

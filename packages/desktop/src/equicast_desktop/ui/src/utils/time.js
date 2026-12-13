import config from '../config/config.json';

const DAY_MS = config.time.dayMs;

/**
 * An ISO date (YYYY-MM-DD) as a long date in UTC; anything unparseable is returned as it came.
 * @param {string} iso
 */
export const formatDate = (iso) => {
  const parsed = new Date(`${iso}T00:00:00Z`);
  return Number.isNaN(parsed.getTime())
    ? iso
    : new Intl.DateTimeFormat(undefined, { dateStyle: 'long', timeZone: 'UTC' }).format(parsed);
};

/** @param {number} time */
export function ago(time) {
  const minutes = Math.max(Math.round((Date.now() - time) / 60_000), 0);
  if (minutes < 60) return `${Math.max(minutes, 1)}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  if (days < config.time.agoMaxDays) return `${days}d ago`;
  return new Date(time).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

/**
 * "Today", "Yesterday", "This week" or the month, so a long list reads as a timeline.
 * @param {number} time
 */
export function bucket(time) {
  const startOfToday = new Date().setHours(0, 0, 0, 0);
  if (time >= startOfToday) return 'Today';
  if (time >= startOfToday - DAY_MS) return 'Yesterday';
  if (time >= startOfToday - config.time.weekDays * DAY_MS) return 'This week';
  return new Date(time).toLocaleDateString(undefined, { month: 'long', year: 'numeric' });
}

/**
 * Seconds as m:ss, for a countdown.
 * @param {number} seconds
 */
export function clock(seconds) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

/** @param {Date} [date] */
export function greeting(date = new Date()) {
  const hour = date.getHours();
  if (hour < config.time.morningUntilHour) return 'Good morning';
  if (hour < config.time.afternoonUntilHour) return 'Good afternoon';
  return 'Good evening';
}

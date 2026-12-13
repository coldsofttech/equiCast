import { roundedPercents } from '../../../../utils/percent.js';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').SectorWeight} SectorWeight */

/**
 * The industries of every sector as one list, largest first, each a share of them all.
 * @param {SectorWeight[]} sectors
 */
export function industryRows(sectors) {
  const totals = new Map();
  sectors
    .flatMap((sector) => sector.industries)
    .forEach(({ name, value }) => totals.set(name, (totals.get(name) ?? 0) + value));
  const ranked = [...totals].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const whole = ranked.reduce((sum, [, value]) => sum + value, 0);
  const shown = roundedPercents(ranked.map(([, value]) => value));
  return ranked.map(([name, value], index) => ({
    name,
    percent: (value / whole) * 100,
    rounded_percent: shown.at(index),
  }));
}

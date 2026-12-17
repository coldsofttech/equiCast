import { normalise } from '../../price/helpers/compareTypes.js';

const PREFIX = 'index:';

/**
 * The market indexes among `instruments`, as things a value chart can be compared with.
 * @param {{ symbol: string, name?: string, instrument_type?: string | null }[]} instruments
 */
export const toIndexItems = (instruments) =>
  instruments
    .filter((item) => normalise(item.instrument_type) === 'index')
    .map((item) => ({
      id: `${PREFIX}${item.symbol}`,
      label: item.name || item.symbol,
      group: 'Index',
    }));

/**
 * The ticker of an index picked from those items, or null for anything else.
 * @param {string} id
 */
export const indexSymbol = (id) => (id.startsWith(PREFIX) ? id.slice(PREFIX.length) : null);

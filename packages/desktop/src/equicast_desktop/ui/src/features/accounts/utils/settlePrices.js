import { awaitsPrice } from './sortHoldings.js';

/** @param {any} holding */
const mark = (holding) => (awaitsPrice(holding) ? { ...holding, noPrice: true } : holding);

/**
 * Once the page has given up waiting for prices, marks every holding still without one as having
 * no price, and clears the account's unpriced count, so its profit or loss shows (an unpriced
 * holding counts at cost) instead of "Loading…". Until then the state is returned as it is.
 *
 * @template {{ gaveUp: boolean, account: any, holdings: any[], pies: any[] }} T
 * @param {T} state
 * @returns {T}
 */
export function settled(state) {
  if (!state.gaveUp) return state;
  return {
    ...state,
    account: state.account && { ...state.account, unpriced_count: 0 },
    holdings: state.holdings.map(mark),
    pies: state.pies.map((pie) => ({ ...pie, holdings: pie.holdings.map(mark) })),
  };
}

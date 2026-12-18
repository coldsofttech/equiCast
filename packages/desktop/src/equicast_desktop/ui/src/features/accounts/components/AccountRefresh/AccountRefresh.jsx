import { RefreshSignal, useMinuteRefresh } from '../../../../hooks/refreshSignal.js';
import { useSyncRefresh } from '../../../../hooks/useSyncRefresh.js';

/**
 * Gives everything inside it a refresh signal that goes up every minute, and every few seconds
 * while market data is downloading, so an account page loads its figures again as the data arrives
 * and any glitch is mended by the next round.
 * @param {object} props
 * @param {import('react').ReactNode} props.children
 */
export function AccountRefresh({ children }) {
  const refresh = useMinuteRefresh() + useSyncRefresh();
  return <RefreshSignal.Provider value={refresh}>{children}</RefreshSignal.Provider>;
}

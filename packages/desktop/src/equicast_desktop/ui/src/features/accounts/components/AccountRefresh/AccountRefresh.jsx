import { RefreshSignal, useMinuteRefresh } from '../../../../hooks/refreshSignal.js';

/**
 * Gives everything inside it a refresh signal that goes up every minute, so an account page loads
 * its figures again and any glitch is mended by the next round.
 * @param {object} props
 * @param {import('react').ReactNode} props.children
 */
export function AccountRefresh({ children }) {
  const refresh = useMinuteRefresh();
  return <RefreshSignal.Provider value={refresh}>{children}</RefreshSignal.Provider>;
}

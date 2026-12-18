import config from '../../../config/config.js';
import { useMediaQuery } from '../../../hooks/useMediaQuery.js';

const { accountCounts, accountBreakpoints } = config.dashboard;

/** How many account cards the Dashboard shows: more as the window gets wider. */
export function useAccountCount() {
  const medium = useMediaQuery(accountBreakpoints.medium);
  const wide = useMediaQuery(accountBreakpoints.wide);
  if (wide) return accountCounts.wide;
  return medium ? accountCounts.medium : accountCounts.narrow;
}

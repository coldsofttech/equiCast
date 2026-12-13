import accountIcons from '../../config/account-icons.json';
import goalIcons from '../../config/goal-icons.json';
import pieIcons from '../../config/pie-icons.json';
import watchlistIcons from '../../config/watchlist-icons.json';

/**
 * The icons offered for each kind of item. Each set is a JSON file of `{ key, label }` entries in
 * `src/config/`, where `key` is stored as `bs:` + a Bootstrap Icons export name. To offer another
 * icon, add an entry to a file and register the icon in `iconRegistry.js`.
 */
export const ACCOUNT_ICONS = accountIcons;
export const PIE_ICONS = pieIcons;
export const GOAL_ICONS = goalIcons;
export const WATCHLIST_ICONS = watchlistIcons;

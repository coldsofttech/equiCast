import accountIcons from '../data/account-icons.json';
import pieIcons from '../data/pie-icons.json';
import { ICON_COMPONENTS } from './iconRegistry.js';

/**
 * The icons offered for each kind of item. Each set is a JSON file of `{ key, label }` entries in
 * `src/data/`, where `key` is stored as `bs:` + a Bootstrap Icons export name. To offer another
 * icon, add an entry to a file and register the icon in `iconRegistry.js`.
 */
export const ACCOUNT_ICONS = accountIcons;
export const PIE_ICONS = pieIcons;

/** Shows a stored icon key from any set, or nothing when it is empty or unknown. */
export function Icon({ name, size = 22 }) {
  const Component = name ? ICON_COMPONENTS[name] : undefined;
  if (!Component) return null;
  return <Component size={size} aria-hidden="true" />;
}

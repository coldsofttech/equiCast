import { createElement } from 'react';
import { ICON_COMPONENTS } from './helpers/iconRegistry.js';

const COMPONENTS = new Map(Object.entries(ICON_COMPONENTS));

/**
 * Shows a stored icon key from any set, or nothing when it is empty or unknown.
 *
 * @param {object} props
 * @param {string} [props.name]
 * @param {number} [props.size]
 */
export function Icon({ name, size = 22 }) {
  const Component = name ? COMPONENTS.get(name) : undefined;
  if (!Component) return null;
  // The lookup returns the same module-level component every time; createElement keeps the
  // compiler lint from reading it as a component made during render.
  return createElement(Component, { size, 'aria-hidden': 'true' });
}

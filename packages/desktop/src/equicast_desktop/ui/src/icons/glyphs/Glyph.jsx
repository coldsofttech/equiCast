import config from '../../config/config.json';

/**
 * The shared <svg> wrapper for fixed UI glyphs (not the user-pickable icons in `icons/`).
 *
 * @param {object} props
 * @param {number} [props.size]
 * @param {number} [props.strokeWidth]
 * @param {import('react').ReactNode} [props.children]
 */
export function Glyph({
  size = config.glyphs.size,
  strokeWidth = config.glyphs.strokeWidth,
  children,
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  );
}

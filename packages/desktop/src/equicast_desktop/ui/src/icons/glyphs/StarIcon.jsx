import { Glyph } from './Glyph.jsx';

/** A star; `filled` colours it in.
 * @param {{ size?: number, strokeWidth?: number, filled?: boolean }} props */
export function StarIcon({ filled = false, ...props }) {
  return (
    <Glyph {...props}>
      <path
        d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z"
        fill={filled ? 'currentColor' : 'none'}
      />
    </Glyph>
  );
}

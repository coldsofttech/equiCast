import { Glyph } from './Glyph.jsx';

/** A target. @param {{ size?: number, strokeWidth?: number }} props */
export function TargetIcon(props) {
  return (
    <Glyph {...props}>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1" />
    </Glyph>
  );
}

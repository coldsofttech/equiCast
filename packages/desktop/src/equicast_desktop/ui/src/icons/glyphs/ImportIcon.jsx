import { Glyph } from './Glyph.jsx';

/** An arrow into a tray. @param {{ size?: number, strokeWidth?: number }} props */
export function ImportIcon(props) {
  return (
    <Glyph {...props}>
      <path d="M12 3v12" />
      <path d="m7 10 5 5 5-5" />
      <path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" />
    </Glyph>
  );
}

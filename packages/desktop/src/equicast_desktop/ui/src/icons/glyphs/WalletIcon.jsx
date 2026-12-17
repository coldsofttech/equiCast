import { Glyph } from './Glyph.jsx';

/** A wallet. @param {{ size?: number, strokeWidth?: number }} props */
export function WalletIcon(props) {
  return (
    <Glyph {...props}>
      <path d="M19 7V5a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h14a1 1 0 0 1 1 1v3" />
      <path d="M4 6v12a2 2 0 0 0 2 2h13a1 1 0 0 0 1-1v-3" />
      <path d="M20 12h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1z" />
    </Glyph>
  );
}

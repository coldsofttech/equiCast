import { useState } from 'react';
import config from '../../../../config/config.json';

/**
 * A note beside a symbol, saved on leaving the box or pressing Enter.
 * @param {object} props
 * @param {string} props.symbol
 * @param {string} props.note
 * @param {(note: string) => void} props.onSave
 */
export function NoteCell({ symbol, note, onSave }) {
  const [text, setText] = useState(note);
  const save = () => {
    if (text.trim() !== note) onSave(text.trim());
  };
  return (
    <input
      className="watchlist-note"
      aria-label={`Note for ${symbol}`}
      value={text}
      maxLength={config.watchlists.noteMaxLength}
      onChange={(event) => setText(event.target.value)}
      onBlur={save}
      onKeyDown={(event) => {
        if (event.key === 'Enter') save();
      }}
    />
  );
}

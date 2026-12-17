import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { PieMoveForm } from '../PieMoveForm/PieMoveForm.jsx';

/**
 * The Import and Export dialog of a pie, shown in the same centred style as Create account.
 *
 * @param {object} props
 * @param {'import' | 'export' | null} props.mode The dialog is open while this is set.
 * @param {{ symbol: string, quantity: number }[]} props.options What can be moved.
 * @param {boolean} props.loading True while the options are still being read.
 * @param {string} props.error Why the options could not be read, if they could not.
 * @param {Record<string, { name?: string, icon_url?: string, instrument_type?: string }>} props.instruments
 * @param {() => void} props.onClose
 * @param {(move: {symbol: string, percent: number}) => Promise<void>} props.onSubmit
 */
export function PieMoveDialog({ mode, options, loading, error, instruments, onClose, onSubmit }) {
  const title = mode === 'import' ? 'Import into pie' : 'Export to account';
  return (
    <Spotlight open={mode !== null} label={title} onClose={onClose}>
      <div className="spotlight-confirm">
        <h2>{title}</h2>
        {loading && (
          <p className="muted" role="status">
            Loading holdings…
          </p>
        )}
        {error && (
          <p className="login-error" role="alert">
            {error}
          </p>
        )}
        {mode && !loading && !error && (
          <PieMoveForm
            mode={mode}
            options={options}
            instruments={instruments}
            onSubmit={onSubmit}
          />
        )}
      </div>
    </Spotlight>
  );
}

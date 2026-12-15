import './ImportProgress.css';
import '../PageLoading/PageLoading.css';
import { useImportProgress } from '../../../hooks/useImportProgress.js';
import { LogoMark } from '../Logo/Logo.jsx';
import { Spotlight } from '../Spotlight/Spotlight.jsx';

const STAGES = new Map([
  ['rates', 'Looking up exchange rates'],
  ['tickers', 'Looking up symbols'],
  ['saving', 'Saving to database'],
]);

/** @param {number | null} seconds */
function timeLeft(seconds) {
  if (seconds === null) return 'Working out the time left…';
  if (seconds < 60) return `About ${Math.max(1, seconds)} s left`;
  return `About ${Math.ceil(seconds / 60)} min left`;
}

/**
 * What an import preview is doing, or why it did not reach the review page.
 *
 * @param {object} props
 * @param {null | { id: string, fileName: string, entries: number, saving?: boolean,
 *   outcome?: 'error' | 'empty', message?: string }} props.run Null when there is nothing to show.
 * @param {() => void} props.onClose Cancels a running preview, or dismisses its outcome.
 */
export function ImportProgress({ run, onClose }) {
  const running = run !== null && !run.outcome;
  const { stage, done, total, secondsLeft } = useImportProgress(running ? run.id : null);
  if (!run) return null;
  const entries = `${run.entries} ${run.entries === 1 ? 'entry' : 'entries'}`;
  return (
    // While running, only the Cancel button cancels, so a stray click does not lose the wait.
    <Spotlight open label="Import" onClose={running ? () => {} : onClose}>
      <div className="spotlight-confirm import-progress">
        <h2>{running ? `Importing ${entries}` : TITLES[run.outcome]}</h2>
        <p className="muted">{run.fileName}</p>
        {running ? (
          <>
            <span className="page-spinner" aria-hidden="true">
              <LogoMark size={48} />
            </span>
            <p role="status">
              {total
                ? `${STAGES.get(stage)}: ${done} of ${total}`
                : run.saving
                  ? 'Saving to database…'
                  : 'Reading the file…'}
            </p>
            {total > 0 && (
              <>
                <progress aria-label={STAGES.get(stage)} value={done} max={total} />
                <p className="muted">{timeLeft(secondsLeft)}</p>
              </>
            )}
          </>
        ) : (
          <p className={run.outcome === 'error' ? 'login-error' : undefined} role="alert">
            {run.message}
          </p>
        )}
        {!(running && run.saving) && (
          <button type="button" className="login-submit" data-autofocus onClick={onClose}>
            {running ? 'Cancel' : 'Close'}
          </button>
        )}
      </div>
    </Spotlight>
  );
}

const TITLES = { error: 'Import failed', empty: 'Nothing to import' };

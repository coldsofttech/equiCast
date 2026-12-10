import './DataStatus.css';
import { PieProgress } from '../../../../charts/pie/PieProgress.jsx';
import { clock } from '../../../../utils/time.js';
import { useCountdown } from '../../../../hooks/useCountdown.js';

/** @type {Record<string, string>} */
const PHASE_LABELS = {
  prices: 'Downloading prices',
  profiles: 'Looking up websites and growth',
  waiting: 'Paused, resuming',
};

/**
 * Where the Screener's local data stands, for the right of the title: a pie while it downloads.
 * @param {{
 *   status?: {
 *     state?: string,
 *     phase?: string,
 *     done: number,
 *     total: number,
 *     ready: number,
 *     in_scope?: number,
 *     resume_in?: number,
 *     rate_limited?: boolean,
 *     error?: string,
 *     last_completed?: string | null,
 *   } | null,
 *   error?: string | null,
 *   hidingSome?: boolean,
 *   onRefresh: () => void,
 * }} props
 */
export function DataStatus({ status, error, hidingSome = false, onRefresh }) {
  const pauseLeft = useCountdown(status?.resume_in ?? 0);
  if (error && !status) {
    return (
      <p className="login-error screener-data" role="alert">
        {error}
      </p>
    );
  }
  if (!status) return null;
  if (status.state === 'running') {
    return (
      <div className="screener-data" role="status">
        <PieProgress
          value={status.done}
          max={status.total}
          label="Refresh progress"
          paused={status.phase === 'waiting'}
        />
        <span>
          {PHASE_LABELS[status.phase ?? 'prices'] ?? PHASE_LABELS.prices}
          {status.phase === 'waiting' && pauseLeft > 0 ? ` in ${clock(pauseLeft)}` : ''}…{' '}
          {status.done.toLocaleString()} of {status.total.toLocaleString()}
        </span>
      </div>
    );
  }
  if (status.state === 'failed') {
    return (
      <div className="screener-data screener-alert" role="alert">
        <span className="screener-alert-icon" aria-hidden="true">
          !
        </span>
        <div className="screener-alert-text">
          <strong>
            {status.rate_limited
              ? 'Yahoo Finance is limiting requests'
              : 'The data refresh stopped'}
          </strong>
          <span>
            {status.rate_limited
              ? 'Too many requests were sent. The data downloaded so far is kept; try again in a few minutes.'
              : `${status.error ? `${status.error}. ` : ''}The data downloaded so far is kept.`}
          </span>
        </div>
        <button type="button" className="screener-alert-action" onClick={onRefresh}>
          Try again
        </button>
      </div>
    );
  }
  if (status.ready === 0) {
    return (
      <div className="screener-data" role="status">
        <span>The data has not been downloaded yet.</span>
        <button type="button" className="screener-clear" onClick={onRefresh}>
          Download now
        </button>
      </div>
    );
  }
  const when = status.last_completed ? new Date(status.last_completed).toLocaleString() : null;
  return (
    <p className="muted screener-data" role="status">
      {(hidingSome ? (status.in_scope ?? status.ready) : status.ready).toLocaleString()}
      <span className="screener-data-long">
        {hidingSome ? ' securities in your scope' : ' securities'}
      </span>
      {when && (
        <>
          {' · '}
          <span className="screener-data-long">updated </span>
          {when}
        </>
      )}
    </p>
  );
}

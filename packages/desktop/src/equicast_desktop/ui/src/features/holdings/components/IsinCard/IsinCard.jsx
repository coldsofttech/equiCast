import './IsinCard.css';
import { useEffect, useId, useState } from 'react';
import {
  BsBoxArrowUpRight,
  BsChevronDown,
  BsExclamationTriangleFill,
  BsInfoCircle,
} from 'react-icons/bs';
import { clearIsin, getIsin, setIsin } from '../../../../api/isin/index.js';

/** @type {Record<string, string>} */
const SOURCES = { user: 'set by you', community: 'community list', provider: 'market provider' };

/**
 * @typedef {object} Resolved
 * @property {string | null} isin
 * @property {string | null} source
 * @property {string | null} report_url
 */

/**
 * The ISIN of a holding as a badge: a warning when it is missing, otherwise the ISIN. Clicking it
 * opens a panel to set your own or report it. Loads on its own, so give it a `key` that changes
 * with the instrument. Render it inside a wrapping flex row of badges.
 * @param {object} props
 * @param {number} props.userId
 * @param {{ symbol: string, exchange?: string, name?: string, quote_type?: string }} props.instrument
 */
export function IsinCard({ userId, instrument }) {
  const { symbol, exchange, name, quote_type: type } = instrument;
  const panelId = useId();
  const [resolved, setResolved] = useState(/** @type {Resolved | null} */ (null));
  const [value, setValue] = useState('');
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [reportUrl, setReportUrl] = useState('');

  useEffect(() => {
    let current = true;
    getIsin(userId, symbol, { exchange, name, instrument_type: type })
      .then((body) => {
        if (current) setResolved(body);
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [userId, symbol, exchange, name, type]);

  /** @param {() => Promise<boolean | void>} action */
  const run = async (action) => {
    setBusy(true);
    setError('');
    try {
      const keepOpen = await action();
      setReportUrl((was) => (keepOpen === true ? was : ''));
      setResolved(await getIsin(userId, symbol, { exchange, name, instrument_type: type }));
      setOpen(keepOpen === true);
      setValue('');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  /** @param {import('react').FormEvent} event */
  const save = (event) => {
    event.preventDefault();
    run(async () => {
      await setIsin(userId, symbol, exchange ?? '', value);
    });
  };

  // Saves locally, then opens the prefilled issue; if the window is blocked, keep the link.
  const saveAndReport = () =>
    run(async () => {
      const { report_url: url } = await setIsin(userId, symbol, exchange ?? '', value, {
        report: true,
        name,
        instrument_type: type,
      });
      if (window.open(url, '_blank', 'noopener,noreferrer')) return false;
      setReportUrl(url);
      return true;
    });

  if (!resolved) {
    return error ? (
      <span className="login-error" role="alert">
        {error}
      </span>
    ) : null;
  }

  const missing = !resolved.isin;
  return (
    <>
      <button
        type="button"
        className={`chip isin-chip${missing ? ' isin-chip--warning' : ''}`}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((was) => !was)}
      >
        {missing && <BsExclamationTriangleFill aria-hidden="true" />}
        {missing ? 'ISIN missing' : resolved.isin}
        <BsChevronDown className="isin-chip-caret" aria-hidden="true" />
      </button>
      {open && <span className="isin-break" />}
      {open && (
        <div id={panelId} className={`isin-panel${missing ? ' isin-panel--warning' : ''}`}>
          <p className="isin-panel-message">
            {missing ? (
              <BsExclamationTriangleFill aria-hidden="true" />
            ) : (
              <BsInfoCircle aria-hidden="true" />
            )}
            {missing
              ? 'No ISIN was found for this holding'
              : `Source: ${SOURCES[resolved.source ?? '']}`}
          </p>
          <form className="isin-panel-form" onSubmit={save}>
            <label className="login-field">
              <span className="visually-hidden">ISIN</span>
              <input
                value={value}
                onChange={(event) => setValue(event.target.value)}
                placeholder={missing ? 'Enter your own ISIN' : 'Enter a different ISIN'}
                maxLength={12}
                autoComplete="off"
              />
            </label>
            <button
              type="submit"
              className="login-submit isin-save-local"
              disabled={busy || !value.trim()}
            >
              Save
            </button>
            <button
              type="button"
              className="login-submit"
              disabled={busy || !value.trim()}
              onClick={saveAndReport}
            >
              Save &amp; report
            </button>
          </form>
          <div className="isin-panel-actions">
            {resolved.source === 'user' && (
              <button
                type="button"
                className="profile-link"
                disabled={busy}
                onClick={() => run(() => clearIsin(userId, symbol, exchange ?? ''))}
              >
                Use default
              </button>
            )}
            {(reportUrl || (missing && resolved.report_url)) && (
              <a
                className="profile-link isin-panel-link"
                href={reportUrl || resolved.report_url || undefined}
                target="_blank"
                rel="noopener noreferrer"
              >
                Report it to the community
                <BsBoxArrowUpRight aria-hidden="true" />
              </a>
            )}
          </div>
          {error && (
            <p className="login-error isin-panel-error" role="alert">
              {error}
            </p>
          )}
        </div>
      )}
    </>
  );
}

/**
 * The title of the review with the Import button, a slim bar that appears once the title scrolls
 * away, and the error from the last attempt.
 *
 * @param {{ accountName?: string, isTrades: boolean, scrolled: boolean,
 *   headingRef: import('react').Ref<HTMLHeadingElement>, count: number, disabled: boolean,
 *   onImport: () => void, error: string }} props
 */
export function ReviewHeading({
  accountName,
  isTrades,
  scrolled,
  headingRef,
  count,
  disabled,
  onImport,
  error,
}) {
  return (
    <>
      {scrolled && (
        <div className="import-titlebar">
          <h2 className="import-titlebar-title">Import</h2>
          {accountName && <span className="chip">{accountName}</span>}
        </div>
      )}
      <div className="page-heading">
        <div>
          <h1 id="import-review-title" ref={headingRef} className="page-title">
            Review your import
          </h1>
          <p className="muted">
            {accountName ? `Into ${accountName}. ` : ''}
            {isTrades
              ? 'Trades are replayed in date order. Tick the holdings to bring in, then import.'
              : 'Tick the positions to bring in, then import.'}
          </p>
        </div>
        <button
          type="button"
          className="login-submit profile-save"
          disabled={disabled}
          onClick={onImport}
        >
          Import {count} {count === 1 ? 'position' : 'positions'}
        </button>
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
    </>
  );
}

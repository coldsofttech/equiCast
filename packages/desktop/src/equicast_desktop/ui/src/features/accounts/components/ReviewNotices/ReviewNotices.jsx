/**
 * What the reader should know about the file before importing: tickers left out because they were
 * imported before, notes from the preview, and corporate actions that are not applied.
 *
 * @param {{ alreadyImported: string[], notes: string[],
 *   corporateActions: { ticker: string, action: string }[] }} props
 */
export function ReviewNotices({ alreadyImported, notes, corporateActions }) {
  return (
    <>
      {alreadyImported.length > 0 && (
        <p className="muted" role="note">
          {alreadyImported.length === 1
            ? 'One ticker of this file was'
            : 'Some tickers of this file were'}{' '}
          imported from it earlier and are left out: {alreadyImported.join(', ')}.
        </p>
      )}
      {notes.map((note) => (
        <p key={note} className="muted" role="note">
          {note}
        </p>
      ))}
      {corporateActions.length > 0 && (
        <p className="login-error" role="status">
          Your file has {corporateActions.length === 1 ? 'a corporate action' : 'corporate actions'}{' '}
          for {[...new Set(corporateActions.map((a) => a.ticker))].join(', ')} (
          {[...new Set(corporateActions.map((a) => a.action))].join(', ')}). They are not applied,
          so check the share count after importing.
        </p>
      )}
    </>
  );
}

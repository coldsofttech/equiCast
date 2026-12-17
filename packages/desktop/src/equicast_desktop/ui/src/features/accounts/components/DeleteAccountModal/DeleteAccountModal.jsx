import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';

/**
 * Asks to confirm before an account is deleted for good.
 *
 * @param {object} props
 * @param {boolean} props.open
 * @param {string} props.name The account's name.
 * @param {string} props.error Why the last attempt failed, if it did.
 * @param {boolean} props.busy Whether the delete is under way.
 * @param {() => void} props.onConfirm
 * @param {() => void} props.onClose
 */
export function DeleteAccountModal({ open, name, error, busy, onConfirm, onClose }) {
  return (
    <Spotlight open={open} label="Delete account" onClose={onClose}>
      <div className="spotlight-confirm">
        <h2>Delete account</h2>
        <p>
          This will permanently delete <strong>{name}</strong>. This action cannot be undone.
        </p>
        {error && (
          <p className="login-error" role="alert">
            {error}
          </p>
        )}
        <div className="profile-actions">
          <button type="button" className="settings-delete" disabled={busy} onClick={onConfirm}>
            Delete account
          </button>
          <button type="button" className="button-outline" data-autofocus onClick={onClose}>
            Cancel
          </button>
        </div>
      </div>
    </Spotlight>
  );
}

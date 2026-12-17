import { BsPencil, BsTrash, BsUpload } from 'react-icons/bs';

/**
 * The icon buttons beside an account's heading: import holdings, delete and edit.
 *
 * @param {object} props
 * @param {boolean} props.importing Whether an import is under way.
 * @param {() => void} props.onImport
 * @param {() => void} props.onDelete
 * @param {() => void} props.onEdit
 */
export function AccountActions({ importing, onImport, onDelete, onEdit }) {
  return (
    <div className="account-actions">
      <button
        type="button"
        className="icon-button"
        aria-label="Import holdings"
        title="Import holdings"
        disabled={importing}
        onClick={onImport}
      >
        <BsUpload aria-hidden="true" />
      </button>
      <button
        type="button"
        className="icon-button icon-button-danger"
        aria-label="Delete account"
        title="Delete account"
        onClick={onDelete}
      >
        <BsTrash aria-hidden="true" />
      </button>
      <button
        type="button"
        className="icon-button"
        aria-label="Edit account"
        title="Edit account"
        onClick={onEdit}
      >
        <BsPencil aria-hidden="true" />
      </button>
    </div>
  );
}

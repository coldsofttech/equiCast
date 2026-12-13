import { updateAccount } from '../../../../api/accounts/index.js';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { AccountForm } from '../AccountForm/AccountForm.jsx';

/**
 * The modal that changes an account's details. Closing it discards the changes.
 *
 * @param {object} props
 * @param {boolean} props.open
 * @param {{ id: number, name: string, description: string, account_type: string, vendor: string,
 *   icon: string | null }} props.account
 * @param {() => void} props.onClose
 * @param {(account: any) => void} props.onSaved
 */
export function EditAccountModal({ open, account, onClose, onSaved }) {
  return (
    <Spotlight open={open} label="Edit account" onClose={onClose}>
      <div className="spotlight-confirm">
        <h2>Edit account</h2>
        <AccountForm
          account={account}
          submitLabel="Save changes"
          onSubmit={async (details) => {
            onSaved(await updateAccount(account.id, details));
            onClose();
          }}
        />
      </div>
    </Spotlight>
  );
}

import { updatePie } from '../../../../api/accounts/index.js';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { PieForm } from '../PieForm/PieForm.jsx';

/**
 * The modal that changes a pie's name, description and icon. Closing it discards the changes.
 *
 * @param {object} props
 * @param {boolean} props.open
 * @param {number} props.accountId
 * @param {{ id: number, name: string, description: string, icon: string | null }} props.pie
 * @param {() => void} props.onClose
 * @param {(pie: { id: number, name: string, description: string, icon: string }) => void} props.onSaved
 */
export function EditPieModal({ open, accountId, pie, onClose, onSaved }) {
  return (
    <Spotlight open={open} label="Edit pie" onClose={onClose}>
      <div className="spotlight-confirm">
        <h2>Edit pie</h2>
        <PieForm
          submitLabel="Save changes"
          initial={pie}
          onSubmit={async (values) => {
            onSaved(await updatePie(accountId, pie.id, values));
            onClose();
          }}
        />
      </div>
    </Spotlight>
  );
}

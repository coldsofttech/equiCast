import { BsBoxArrowInDown, BsBoxArrowUp, BsPencil, BsSliders } from 'react-icons/bs';

/**
 * The pie page's heading buttons.
 *
 * @param {object} props
 * @param {() => void} props.onImport
 * @param {() => void} props.onExport
 * @param {() => void} props.onEditAllocations
 * @param {() => void} props.onEditPie
 */
export function PieActions({ onImport, onExport, onEditAllocations, onEditPie }) {
  const actions = [
    { label: 'Import', Glyph: BsBoxArrowInDown, onClick: onImport },
    { label: 'Export', Glyph: BsBoxArrowUp, onClick: onExport },
    { label: 'Edit allocations', Glyph: BsSliders, onClick: onEditAllocations },
    { label: 'Edit pie', Glyph: BsPencil, onClick: onEditPie },
  ];
  return (
    <div className="account-actions">
      {actions.map(({ label, Glyph, onClick }) => (
        <button
          key={label}
          type="button"
          className="icon-button"
          aria-label={label}
          title={label}
          onClick={onClick}
        >
          <Glyph aria-hidden="true" />
        </button>
      ))}
    </div>
  );
}

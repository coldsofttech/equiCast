import { useNavigate } from 'react-router-dom';
import { ImportIcon } from '../../../icons/glyphs/ImportIcon.jsx';
import config from '../../../config/config.js';

const { routes } = config.dock;

/** Tray icon: opens the import of transactions into an account. */
export function ImportTool() {
  const navigate = useNavigate();
  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Import"
      title="Import"
      onClick={() => navigate(routes.import)}
    >
      <ImportIcon />
    </button>
  );
}

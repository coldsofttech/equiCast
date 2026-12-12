import config from '../../../../config/config.json';
import { ProBadge } from '../ProBadge/ProBadge.jsx';
import './ProNote.css';

/** Opens the settings page, where a license is added. */
function openLicenseSettings() {
  window.location.hash = config.dock.routes.appSettings;
}

/**
 * Stands where a Pro part is locked. It does not say why, but leads to where a license is added.
 * @param {object} props
 * @param {string} props.children What Pro adds here.
 */
export function ProNote({ children }) {
  return (
    <div className="pro-note">
      <ProBadge />
      <p className="pro-note__text">Available with Pro: {children}</p>
      <button type="button" className="pro-note__action" onClick={openLicenseSettings}>
        Manage license
      </button>
    </div>
  );
}

import { useNavigate } from 'react-router-dom';
import { SettingsIcon } from '../../../icons/glyphs/glyphs.jsx';
import config from '../../../config/config.json';

const { routes } = config.dock;

/** Gear icon: the settings that belong to this computer rather than to an account. */
export function AppSettingsTool() {
  const navigate = useNavigate();
  return (
    <button
      type="button"
      className="dock-button"
      aria-label="App settings"
      title="App settings"
      onClick={() => navigate(routes.appSettings)}
    >
      <SettingsIcon />
    </button>
  );
}

import { useNavigate } from 'react-router-dom';
import { WalletIcon } from '../../../icons/glyphs/WalletIcon.jsx';
import config from '../../../config/config.js';
import { shortcut } from '../../../utils/shortcuts.js';

const { routes } = config.dock;
const keys = shortcut('accounts');

/** Wallet icon: opens all accounts. Its Ctrl+Shift+A shortcut is handled with the other dock shortcuts. */
export function AccountsTool() {
  const navigate = useNavigate();
  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Accounts"
      aria-keyshortcuts={keys.aria}
      title={`All accounts (${keys.label})`}
      onClick={() => navigate(routes.accounts)}
    >
      <WalletIcon />
    </button>
  );
}

import { useEffect, useState } from 'react';
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom';
import { getRecovery } from './api/users/index.js';
import config from './config/config.json';
import { Dock } from './features/components/Dock/Dock.jsx';
import { AccountDetail } from './features/pages/AccountDetail/AccountDetail.jsx';
import { Accounts } from './features/pages/Accounts/Accounts.jsx';
import { GlobalSettings } from './features/pages/GlobalSettings/GlobalSettings.jsx';
import { Dashboard } from './features/pages/Dashboard/Dashboard.jsx';
import { HoldingDetail } from './features/pages/HoldingDetail/HoldingDetail.jsx';
import { Login } from './features/pages/Login/Login.jsx';
import { Profile } from './features/pages/Profile/Profile.jsx';
import { Screener } from './features/pages/Screener/Screener.jsx';
import { RecoverySetup } from './features/pages/RecoverySetup/RecoverySetup.jsx';
import { Settings } from './features/pages/Settings/Settings.jsx';

const THEME_KEY = config.theme.storageKey;
const DEFAULT_THEME = config.theme.default;

function initialTheme() {
  try {
    return localStorage.getItem(THEME_KEY) === 'light' ? 'light' : DEFAULT_THEME;
  } catch {
    return DEFAULT_THEME;
  }
}

export function App() {
  const [theme, setTheme] = useState(initialTheme);
  // Held in memory only, so the login screen shows on every launch.
  const [user, setUser] = useState(/** @type {{ id: number, currency: string } | null} */ (null));
  // null while it is being checked after sign-in.
  const [hasRecovery, setHasRecovery] = useState(/** @type {boolean | null} */ (null));
  const [balancesHidden, setBalancesHidden] = useState(false);
  // The app settings opened from the login screen, before anyone has signed in.
  const [appSettingsOpen, setAppSettingsOpen] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch {
      // storage unavailable: the choice lasts for this session only
    }
  }, [theme]);

  // After sign-in, accounts without security questions must set them before anything else.
  /** @param {{ id: number, currency: string }} signedInUser */
  function signedIn(signedInUser) {
    setUser(signedInUser);
    setHasRecovery(null);
    getRecovery(signedInUser.id)
      .then((body) => setHasRecovery(body.questions.length > 0))
      .catch(() => setUser(null));
  }

  if (!user && appSettingsOpen) {
    return (
      <main className="page">
        <GlobalSettings onBack={() => setAppSettingsOpen(false)} />
      </main>
    );
  }
  if (!user) {
    return <Login onSignedIn={signedIn} onOpenSettings={() => setAppSettingsOpen(true)} />;
  }
  if (hasRecovery === null) return null;

  return (
    <HashRouter>
      <Dock
        theme={theme}
        onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
        balancesHidden={balancesHidden}
        onToggleBalances={() => setBalancesHidden(!balancesHidden)}
        user={user}
        currency={user.currency}
        onLogout={() => setUser(null)}
      />
      <main className="page">
        {!hasRecovery ? (
          <RecoverySetup user={user} onDone={() => setHasRecovery(true)} />
        ) : (
        <Routes>
          <Route path="/dashboard" element={<Dashboard user={user} balancesHidden={balancesHidden} />} />
          <Route path="/accounts" element={<Accounts user={user} balancesHidden={balancesHidden} />} />
          <Route
            path="/accounts/:accountId"
            element={<AccountDetail user={user} balancesHidden={balancesHidden} />}
          />
          <Route path="/holdings/:symbol" element={<HoldingDetail user={user} />} />
          <Route path="/screener" element={<Screener />} />
          <Route path="/app-settings" element={<GlobalSettings />} />
          <Route path="/profile" element={<Profile user={user} onSaved={setUser} />} />
          <Route
            path="/settings"
            element={<Settings user={user} onSaved={setUser} onDeleted={() => setUser(null)} />}
          />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
        )}
      </main>
    </HashRouter>
  );
}

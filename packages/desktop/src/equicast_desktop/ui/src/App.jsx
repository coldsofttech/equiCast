import { useEffect, useState } from 'react';
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom';
import { getRecovery } from './api/api.js';
import { Dock } from './components/Dock/Dock.jsx';
import { AccountDetail } from './pages/AccountDetail/AccountDetail.jsx';
import { Accounts } from './pages/Accounts/Accounts.jsx';
import { GlobalSettings } from './pages/GlobalSettings/GlobalSettings.jsx';
import { Dashboard } from './pages/Dashboard/Dashboard.jsx';
import { HoldingDetail } from './pages/HoldingDetail/HoldingDetail.jsx';
import { Login } from './pages/Login/Login.jsx';
import { Profile } from './pages/Profile/Profile.jsx';
import { Screener } from './pages/Screener/Screener.jsx';
import { RecoverySetup } from './pages/RecoverySetup/RecoverySetup.jsx';
import { Settings } from './pages/Settings/Settings.jsx';

const THEME_KEY = 'equicast.theme';

function initialTheme() {
  try {
    return localStorage.getItem(THEME_KEY) === 'light' ? 'light' : 'dark';
  } catch {
    return 'dark';
  }
}

export function App() {
  const [theme, setTheme] = useState(initialTheme);
  // Held in memory only, so the login screen shows on every launch.
  const [user, setUser] = useState(null);
  // null while it is being checked after sign-in.
  const [hasRecovery, setHasRecovery] = useState(null);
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

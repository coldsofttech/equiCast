import { useEffect, useState } from 'react';
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom';
import { logout } from './api/auth/index.js';
import { endSession, onSessionExpired } from './api/core/index.js';
import { getRecovery } from './api/users/index.js';
import { useTheme } from './hooks/useTheme.js';
import { Dock } from './shared/components/Dock/Dock.jsx';
import { LicenseProvider } from './shared/components/LicenseProvider/LicenseProvider.jsx';
import { AccountDetail } from './features/accounts/pages/AccountDetail/AccountDetail.jsx';
import { PieDetail } from './features/accounts/pages/PieDetail/PieDetail.jsx';
import { Accounts } from './features/accounts/pages/Accounts/Accounts.jsx';
import { Help } from './features/help/pages/Help/Help.jsx';
import { GlobalSettings } from './features/settings/pages/GlobalSettings/GlobalSettings.jsx';
import { LicensePlans } from './features/settings/pages/LicensePlans/LicensePlans.jsx';
import { SignedInSettings } from './features/settings/pages/SignedInSettings/SignedInSettings.jsx';
import { Goals } from './features/goals/pages/Goals/Goals.jsx';
import { GoalDetail } from './features/goals/pages/GoalDetail/GoalDetail.jsx';
import { Dashboard } from './features/dashboard/pages/Dashboard/Dashboard.jsx';
import { HoldingDetail } from './features/holdings/pages/HoldingDetail/HoldingDetail.jsx';
import { Login } from './features/auth/pages/Login/Login.jsx';
import { Profile } from './features/profile/pages/Profile/Profile.jsx';
import { Screener } from './features/screener/pages/Screener/Screener.jsx';
import { Watchlists } from './features/watchlists/pages/Watchlists/Watchlists.jsx';
import { RecoverySetup } from './features/auth/pages/RecoverySetup/RecoverySetup.jsx';
import { Import } from './features/accounts/pages/Import/Import.jsx';
import { ImportReview } from './features/accounts/pages/ImportReview/ImportReview.jsx';
import { Settings } from './features/settings/pages/Settings/Settings.jsx';

/** @typedef {import('./features/profile/pages/Profile/Profile.jsx').ProfileUser & { currency: string }} AppUser */

export function App() {
  const [theme, setTheme] = useTheme();
  // Held in memory only, so the login screen shows on every launch.
  const [user, setUser] = useState(/** @type {AppUser | null} */ (null));
  // null while it is being checked after sign-in.
  const [hasRecovery, setHasRecovery] = useState(/** @type {boolean | null} */ (null));
  const [balancesHidden, setBalancesHidden] = useState(false);
  // The app settings opened from the login screen, before anyone has signed in.
  const [appSettingsOpen, setAppSettingsOpen] = useState(false);

  // Why the login screen is showing, when it was not the user who signed out.
  const [loginNotice, setLoginNotice] = useState('');

  useEffect(() => {
    onSessionExpired(() => {
      setUser(null);
      setLoginNotice('Your session ended. Sign in again.');
    });
    return () => onSessionExpired(null);
  }, []);

  // After sign-in, accounts without security questions must set them before anything else.
  /** @param {AppUser} signedInUser */
  function signedIn(signedInUser) {
    // The router reads the URL hash, which outlives a sign-out, so start from the home screen.
    window.location.hash = '';
    setLoginNotice('');
    // Hiding is one person's choice, so it does not carry over to whoever signs in next.
    setBalancesHidden(false);
    setUser(signedInUser);
    setHasRecovery(null);
    getRecovery()
      .then((body) => setHasRecovery(body.questions.length > 0))
      .catch(() => {
        endSession();
        setUser(null);
      });
  }

  if (!user && appSettingsOpen) {
    return (
      <main className="page">
        <GlobalSettings onBack={() => setAppSettingsOpen(false)} />
      </main>
    );
  }
  if (!user) {
    return (
      <Login
        theme={theme}
        onThemeChange={setTheme}
        notice={loginNotice}
        onSignedIn={signedIn}
        onOpenSettings={() => setAppSettingsOpen(true)}
      />
    );
  }
  if (hasRecovery === null) return null;

  return (
    <LicenseProvider>
      <HashRouter>
        <Dock
          theme={theme}
          onThemeChange={setTheme}
          balancesHidden={balancesHidden}
          onToggleBalances={() => setBalancesHidden(!balancesHidden)}
          user={user}
          currency={user.currency}
          onLogout={() => {
            // Signed out here even if the API cannot be told.
            logout().catch(() => {});
            setUser(null);
          }}
        />
        <main className="page">
          {!hasRecovery ? (
            <RecoverySetup onDone={() => setHasRecovery(true)} />
          ) : (
            <Routes>
              <Route
                path="/dashboard"
                element={<Dashboard user={user} balancesHidden={balancesHidden} />}
              />
              <Route
                path="/accounts"
                element={<Accounts user={user} balancesHidden={balancesHidden} />}
              />
              <Route
                path="/accounts/:accountId"
                element={<AccountDetail user={user} balancesHidden={balancesHidden} />}
              />
              <Route
                path="/accounts/:accountId/pies/:pieId"
                element={<PieDetail user={user} balancesHidden={balancesHidden} />}
              />
              <Route
                path="/holdings/:symbol"
                element={<HoldingDetail user={user} balancesHidden={balancesHidden} />}
              />
              <Route path="/screener" element={<Screener user={user} onSaved={setUser} />} />
              <Route
                path="/goals"
                element={<Goals user={user} balancesHidden={balancesHidden} />}
              />
              <Route
                path="/goals/:goalId"
                element={<GoalDetail user={user} balancesHidden={balancesHidden} />}
              />
              <Route path="/watchlists" element={<Watchlists />} />
              <Route path="/watchlists/:watchlistId" element={<Watchlists />} />
              <Route path="/watchlists/built-in/:builtInKey" element={<Watchlists />} />
              <Route path="/app-settings" element={<SignedInSettings />} />
              <Route path="/app-settings/plans" element={<LicensePlans />} />
              <Route
                path="/profile"
                element={
                  <Profile
                    user={user}
                    onSaved={(updated) =>
                      setUser((current) => current && { ...current, ...updated })
                    }
                    onDeleted={() => setUser(null)}
                  />
                }
              />
              <Route path="/import" element={<Import user={user} />} />
              <Route path="/import/review" element={<ImportReview user={user} />} />
              <Route path="/settings" element={<Settings user={user} onSaved={setUser} />} />
              <Route path="/help" element={<Help />} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          )}
        </main>
      </HashRouter>
    </LicenseProvider>
  );
}

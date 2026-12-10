import './Login.css';
import { AccountPicker } from '../../components/AccountPicker/AccountPicker.jsx';
import { LoginBrand } from '../../components/LoginBrand/LoginBrand.jsx';
import { LoginTabs } from '../../components/LoginTabs/LoginTabs.jsx';
import { RecoveryAnswers } from '../../components/RecoveryAnswers/RecoveryAnswers.jsx';
import { useLogin } from '../../hooks/useLogin.js';
import { SettingsIcon } from '../../../../icons/glyphs/glyphs.jsx';
import { PasswordInput } from '../../../../shared/components/PasswordInput/PasswordInput.jsx';
import { RecoveryQuestions } from '../../../../shared/components/RecoveryQuestions/RecoveryQuestions.jsx';
import { ThemeMenu } from '../../../../shared/components/ThemeMenu/ThemeMenu.jsx';
import config from '../../../../config/config.json';

/**
 * Split-screen sign-in: a brand panel and a form with a Sign in / Create account switch.
 * @param {{
 *   onSignedIn: (user: object) => void,
 *   theme: string,
 *   onThemeChange: (theme: string) => void,
 *   onOpenSettings?: () => void,
 *   notice?: string,
 * }} props
 */
export function Login({ onSignedIn, theme, onThemeChange, onOpenSettings, notice }) {
  const login = useLogin(onSignedIn, notice);
  const { mode, creating, recovering, picking, awaitingPick, verified, username } = login;
  const onQuestions = creating && login.questionsStep;

  if (mode === null && !login.error) return null;

  return (
    <div className="login">
      <LoginBrand />
      <main className="login-panel">
        <div className="login-tools">
          <ThemeMenu theme={theme} onChange={onThemeChange} className="login-gear" />
          {onOpenSettings && (
            <button
              type="button"
              className="login-gear"
              aria-label="App settings"
              title="App settings"
              onClick={onOpenSettings}
            >
              <SettingsIcon />
            </button>
          )}
        </div>
        <form className="login-form" onSubmit={login.submit}>
          <LoginTabs creating={creating} disabled={mode === null} onChoose={login.choose} />
          <h1 className="page-title">
            {creating ? 'Create your account' : recovering ? 'Reset your password' : 'Welcome back'}
          </h1>
          {login.notice && (
            <p className="profile-saved" role="status">
              {login.notice}
            </p>
          )}
          {recovering && verified ? (
            <p className="muted">Your answers match. Choose a new password for {username}.</p>
          ) : recovering ? (
            <>
              <p className="muted">Answer your security questions for {username}.</p>
              <RecoveryAnswers
                prompt={login.prompt}
                answers={login.answers}
                onChange={login.setAnswers}
              />
            </>
          ) : picking ? (
            <AccountPicker
              accounts={login.accounts}
              pictures={login.pictures}
              username={username}
              onPick={login.pick}
            />
          ) : onQuestions ? null : (
            <label>
              Username
              <span className="login-field">
                <input
                  type="text"
                  autoComplete="username"
                  required
                  value={username}
                  onChange={(e) => login.setUsername(e.target.value)}
                />
              </span>
            </label>
          )}
          {!awaitingPick && !onQuestions && !(recovering && !verified) && (
            <label>
              {recovering ? 'New password' : 'Password'}
              <PasswordInput
                autoComplete={creating || recovering ? 'new-password' : 'current-password'}
                required
                minLength={creating || recovering ? config.profile.passwordMinLength : undefined}
                value={login.password}
                onChange={(e) => login.setPassword(e.target.value)}
              />
            </label>
          )}
          {recovering && verified && (
            <label htmlFor="login-confirm">
              Confirm new password
              <PasswordInput
                id="login-confirm"
                autoComplete="new-password"
                required
                minLength={config.profile.passwordMinLength}
                value={login.confirm}
                onChange={(e) => login.setConfirm(e.target.value)}
              />
            </label>
          )}
          {onQuestions && login.sets.length > 0 && (
            <RecoveryQuestions
              sets={login.sets}
              value={login.choices}
              onChange={login.setChoices}
            />
          )}
          {(login.error || login.setsError) && (
            <p className="login-error" role="alert">
              {login.error || login.setsError}
            </p>
          )}
          {!awaitingPick && (
            <button
              type="submit"
              className="login-submit"
              disabled={login.busy || mode === null || (onQuestions && login.sets.length === 0)}
            >
              {creating
                ? onQuestions
                  ? 'Create account'
                  : 'Continue'
                : recovering
                  ? verified
                    ? 'Reset password'
                    : 'Verify answers'
                  : 'Continue'}
            </button>
          )}
          {onQuestions && (
            <button type="button" className="profile-link" onClick={login.backToCredentials}>
              Back
            </button>
          )}
          {!creating && !recovering && username && (
            <button type="button" className="profile-link" onClick={login.forgot}>
              Forgot password?
            </button>
          )}
          {recovering && (
            <button type="button" className="profile-link" onClick={login.backToSignIn}>
              Back to sign in
            </button>
          )}
        </form>
      </main>
    </div>
  );
}

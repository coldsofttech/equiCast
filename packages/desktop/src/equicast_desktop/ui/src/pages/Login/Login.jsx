import './Login.css';
import { useEffect, useState } from 'react';
import { authStatus, login, register } from '../../api/api.js';
import { Logo } from '../../components/Logo/Logo.jsx';
import { PasswordInput } from '../../components/PasswordInput/PasswordInput.jsx';

/** Fewer accounts than this are shown as profile tiles; more use the username field. */
const PICKER_LIMIT = 3;
const POINTS =['Track every account in one place', 'Set goals and watch them progress'];

/** Split-screen sign-in: a brand panel and a form with a Sign in / Create account switch. */
export function Login({ onSignedIn }) {
  const [mode, setMode] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    authStatus()
      .then((body) => {
        if (!active) return;
        setAccounts(body.usernames ?? []);
        setMode(body.registered ? 'signin' : 'create');
      })
      .catch((err) => active && setError(err.message));
    return () => {
      active = false;
    };
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      const user =
        mode === 'signin'
          ? await login(username, password)
          : await register(username, password);
      onSignedIn(user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function choose(next) {
    setMode(next);
    setUsername('');
    setPassword('');
    setError('');
  }

  if (mode === null && !error) return null;

  const creating = mode === 'create';
  const picking = !creating && accounts.length > 0 && accounts.length < PICKER_LIMIT;
  const awaitingPick = picking && !username;
  return (
    <div className="login">
      <aside className="login-brand">
        <Logo />
        <div>
          <h2>Know where you stand, and where you&apos;re heading.</h2>
          <p>Your money, your goals and your forecast, kept on this computer.</p>
          <ul className="login-points">
            {POINTS.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
        </div>
      </aside>
      <main className="login-panel">
        <form className="login-form" onSubmit={submit}>
          <div className="login-tabs" role="tablist" aria-label="Account">
            <button
              type="button"
              role="tab"
              aria-selected={!creating}
              disabled={mode === null}
              onClick={() => choose('signin')}
            >
              Sign in
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={creating}
              disabled={mode === null}
              onClick={() => choose('create')}
            >
              Create account
            </button>
          </div>
          <h1 className="page-title">{creating ? 'Create your account' : 'Welcome back'}</h1>
          {picking ? (
            <div className="login-profiles" role="group" aria-label="Choose an account">
              {accounts.map((name) => (
                <button
                  key={name}
                  type="button"
                  className="login-profile"
                  aria-pressed={name === username}
                  onClick={() => {
                    setUsername(name);
                    setPassword('');
                    setError('');
                  }}
                >
                  <span className="login-avatar" aria-hidden="true">
                    {name.charAt(0).toUpperCase()}
                  </span>
                  <span className="login-profile-name">{name}</span>
                </button>
              ))}
            </div>
          ) : (
            <label>
              Username
              <span className="login-field">
                <input
                  type="text"
                  autoComplete="username"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                />
              </span>
            </label>
          )}
          {!awaitingPick && (
            <label>
              Password
              <PasswordInput
                autoComplete={creating ? 'new-password' : 'current-password'}
                required
                minLength={creating ? 8 : undefined}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
          )}
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          {!awaitingPick && (
            <button type="submit" className="login-submit" disabled={busy || mode === null}>
              {creating ? 'Create account' : 'Continue'}
            </button>
          )}
        </form>
      </main>
    </div>
  );
}

import { useEffect, useState } from 'react';
import { authStatus, login, register } from '../api.js';
import { Logo } from '../components/Logo.jsx';

const POINTS = ['Track every account in one place', 'Set goals and watch them progress'];

/** Split-screen sign-in: a brand panel and a form with a Sign in / Create account switch. */
export function Login({ onSignedIn }) {
  const [mode, setMode] = useState(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    authStatus()
      .then((body) => active && setMode(body.registered ? 'signin' : 'create'))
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
    setError('');
  }

  if (mode === null && !error) return null;

  const creating = mode === 'create';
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
          <label>
            Password
            <span className="login-field">
              <input
                type={showPassword ? 'text' : 'password'}
                autoComplete={creating ? 'new-password' : 'current-password'}
                required
                minLength={creating ? 8 : undefined}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <button
                type="button"
                className="login-reveal"
                aria-pressed={showPassword}
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </span>
          </label>
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" className="login-submit" disabled={busy || mode === null}>
            {creating ? 'Create account' : 'Continue'}
          </button>
        </form>
      </main>
    </div>
  );
}

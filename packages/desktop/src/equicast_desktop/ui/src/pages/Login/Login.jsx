import './Login.css';
import { useEffect, useState } from 'react';
import {
  authStatus,
  login,
  recoveryPrompt,
  register,
  resetPassword,
  verifyRecovery,
} from '../../api/api.js';
import { LoginBrand } from '../../components/LoginBrand/LoginBrand.jsx';
import { PasswordInput } from '../../components/PasswordInput/PasswordInput.jsx';
import {
  RecoveryQuestions,
  emptyChoices,
  useRecoveryQuestions,
} from '../../components/RecoveryQuestions/RecoveryQuestions.jsx';

/** Fewer accounts than this are shown as profile tiles; more use the username field. */
const PICKER_LIMIT = 3;

/** Split-screen sign-in: a brand panel and a form with a Sign in / Create account switch. */
export function Login({ onSignedIn, onOpenSettings }) {
  const [mode, setMode] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [pictures, setPictures] = useState({});
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const [choices, setChoices] = useState(emptyChoices);
  const [prompt, setPrompt] = useState([]);
  const [answers, setAnswers] = useState(['', '', '']);
  const [confirm, setConfirm] = useState('');
  // Resetting a password has two steps: the answers, then the new password.
  const [verified, setVerified] = useState(false);
  const { sets, error: setsError } = useRecoveryQuestions();

  useEffect(() => {
    let active = true;
    authStatus()
      .then((body) => {
        if (!active) return;
        setAccounts(body.usernames ?? []);
        setPictures(Object.fromEntries((body.profiles ?? []).map((p) => [p.username, p.picture])));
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
    setNotice('');
    if (mode === 'recover' && verified && password !== confirm) {
      setError('The new passwords do not match');
      return;
    }
    setBusy(true);
    try {
      if (mode === 'recover' && !verified) {
        await verifyRecovery(username, answers);
        setVerified(true);
        return;
      }
      if (mode === 'recover') {
        await resetPassword(username, answers, password);
        setVerified(false);
        setMode('signin');
        setPassword('');
        setConfirm('');
        setAnswers(['', '', '']);
        setNotice('Password updated. Sign in with your new password.');
        return;
      }
      const user =
        mode === 'signin'
          ? await login(username, password)
          : await register(username, password, choices);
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
    setConfirm('');
    setAnswers(['', '', '']);
    setChoices(emptyChoices());
    setVerified(false);
    setError('');
    setNotice('');
  }

  async function forgot() {
    setError('');
    setNotice('');
    try {
      const body = await recoveryPrompt(username);
      setPrompt(body.questions);
      setAnswers(['', '', '']);
      setPassword('');
      setConfirm('');
      setVerified(false);
      setMode('recover');
    } catch (err) {
      setError(err.message);
    }
  }

  if (mode === null && !error) return null;

  const creating = mode === 'create';
  const recovering = mode === 'recover';
  const picking =
    !creating && !recovering && accounts.length > 0 && accounts.length < PICKER_LIMIT;
  const awaitingPick = picking && !username;
  return (
    <div className="login">
      <LoginBrand />
      <main className="login-panel">
        {onOpenSettings && (
          <button
            type="button"
            className="login-gear"
            aria-label="App settings"
            title="App settings"
            onClick={onOpenSettings}
          >
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
<circle cx="12" cy="12" r="3" />
<path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z" />
            </svg>
          </button>
        )}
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
          <h1 className="page-title">
            {creating ? 'Create your account' : recovering ? 'Reset your password' : 'Welcome back'}
          </h1>
          {notice && (
            <p className="profile-saved" role="status">
              {notice}
            </p>
          )}
          {recovering && verified ? (
            <p className="muted">Your answers match. Choose a new password for {username}.</p>
          ) : recovering ? (
            <>
              <p className="muted">Answer your security questions for {username}.</p>
              {prompt.map((question, index) => (
                <label key={question}>
                  {question}
                  <span className="login-field">
                    <input
                      type="text"
                      autoComplete="off"
                      required
                      maxLength={100}
                      value={answers[index]}
                      onChange={(e) =>
                        setAnswers(answers.map((a, i) => (i === index ? e.target.value : a)))
                      }
                    />
                  </span>
                </label>
              ))}
            </>
          ) : picking ? (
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
                  <span
                    className={pictures[name] ? 'login-avatar login-avatar-photo' : 'login-avatar'}
                    aria-hidden="true"
                    style={pictures[name] ? { backgroundImage: `url(${pictures[name]})` } : undefined}
                  >
                    {!pictures[name] && name.charAt(0).toUpperCase()}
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
          {!awaitingPick && !(recovering && !verified) && (
            <label>
              {recovering ? 'New password' : 'Password'}
              <PasswordInput
                autoComplete={creating || recovering ? 'new-password' : 'current-password'}
                required
                minLength={creating || recovering ? 8 : undefined}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
          )}
          {recovering && verified && (
            <label>
              Confirm new password
              <PasswordInput
                autoComplete="new-password"
                required
                minLength={8}
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
              />
            </label>
          )}
          {creating && sets.length > 0 && (
            <RecoveryQuestions sets={sets} value={choices} onChange={setChoices} />
          )}
          {(error || setsError) && (
            <p className="login-error" role="alert">
              {error || setsError}
            </p>
          )}
          {!awaitingPick && (
            <button
              type="submit"
              className="login-submit"
              disabled={busy || mode === null || (creating && sets.length === 0)}
            >
              {creating
                ? 'Create account'
                : recovering
                  ? verified
                    ? 'Reset password'
                    : 'Verify answers'
                  : 'Continue'}
            </button>
          )}
          {!creating && !recovering && username && (
            <button type="button" className="profile-link" onClick={forgot}>
              Forgot password?
            </button>
          )}
          {recovering && (
            <button
              type="button"
              className="profile-link"
              onClick={() => {
                setVerified(false);
                setMode('signin');
              }}
            >
              Back to sign in
            </button>
          )}
        </form>
      </main>
    </div>
  );
}

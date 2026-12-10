import { useEffect, useState } from 'react';
import {
  authStatus,
  login,
  recoveryPrompt,
  register,
  resetPassword,
  verifyRecovery,
} from '../../../api/auth/index.js';
import { emptyChoices } from '../../../shared/components/RecoveryQuestions/RecoveryQuestions.jsx';
import { useRecoveryQuestions } from '../../../hooks/useRecoveryQuestions.js';
import config from '../../../config/config.json';

/** Fewer accounts than this are shown as profile tiles; more use the username field. */
const PICKER_LIMIT = config.login.pickerLimit;
const emptyAnswers = () => Array(config.recovery.answerCount).fill('');

/**
 * State and actions behind the sign in, create account and password recovery forms.
 * @param {(user: object) => void} onSignedIn
 * @param {string} [initialNotice] Shown on the form, such as why the user was signed out.
 */
export function useLogin(onSignedIn, initialNotice = '') {
  const [mode, setMode] = useState(/** @type {'signin' | 'create' | 'recover' | null} */ (null));
  const [accounts, setAccounts] = useState([]);
  const [pictures, setPictures] = useState({});
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(initialNotice);
  const [choices, setChoices] = useState(emptyChoices);
  const [prompt, setPrompt] = useState([]);
  const [answers, setAnswers] = useState(emptyAnswers);
  const [confirm, setConfirm] = useState('');
  // Resetting a password has two steps: the answers, then the new password.
  const [verified, setVerified] = useState(false);
  // Creating an account has two steps: username and password, then the security questions.
  const [questionsStep, setQuestionsStep] = useState(false);
  const { sets, error: setsError } = useRecoveryQuestions();

  useEffect(() => {
    let active = true;
    authStatus()
      .then((body) => {
        if (!active) return;
        setAccounts(body.usernames ?? []);
        setPictures(
          Object.fromEntries(
            (body.profiles ?? []).map((/** @type {{ username: string, picture: string }} */ p) => [
              p.username,
              p.picture,
            ]),
          ),
        );
        setMode(body.registered ? 'signin' : 'create');
      })
      .catch((err) => active && setError(err.message));
    return () => {
      active = false;
    };
  }, []);

  /** @param {{ preventDefault: () => void }} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setNotice('');
    if (mode === 'recover' && verified && password !== confirm) {
      setError('The new passwords do not match');
      return;
    }
    if (mode === 'create' && !questionsStep) {
      setQuestionsStep(true);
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
        setAnswers(emptyAnswers());
        setNotice('Password updated. Sign in with your new password.');
        return;
      }
      const user =
        mode === 'signin'
          ? await login(username, password)
          : await register(username, password, choices);
      onSignedIn(user);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  /** @param {'signin' | 'create'} next */
  function choose(next) {
    setMode(next);
    setUsername('');
    setPassword('');
    setConfirm('');
    setAnswers(emptyAnswers());
    setChoices(emptyChoices());
    setVerified(false);
    setQuestionsStep(false);
    setError('');
    setNotice('');
  }

  function backToCredentials() {
    setQuestionsStep(false);
    setError('');
  }

  async function forgot() {
    setError('');
    setNotice('');
    try {
      const body = await recoveryPrompt(username);
      setPrompt(body.questions);
      setAnswers(emptyAnswers());
      setPassword('');
      setConfirm('');
      setVerified(false);
      setMode('recover');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  function backToSignIn() {
    setVerified(false);
    setMode('signin');
  }

  /** @param {string} name */
  function pick(name) {
    setUsername(name);
    setPassword('');
    setError('');
  }

  const creating = mode === 'create';
  const recovering = mode === 'recover';
  const picking = !creating && !recovering && accounts.length > 0 && accounts.length < PICKER_LIMIT;

  return {
    mode,
    creating,
    recovering,
    picking,
    awaitingPick: picking && !username,
    verified,
    questionsStep,
    backToCredentials,
    accounts,
    pictures,
    username,
    setUsername,
    password,
    setPassword,
    confirm,
    setConfirm,
    choices,
    setChoices,
    prompt,
    answers,
    setAnswers,
    sets,
    error,
    setsError,
    notice,
    busy,
    submit,
    choose,
    forgot,
    backToSignIn,
    pick,
  };
}

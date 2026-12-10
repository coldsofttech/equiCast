import { useEffect, useState } from 'react';
import { getRecovery, setRecovery } from '../../../../api/users/index.js';
import {
  RecoveryQuestions,
  emptyChoices,
} from '../../../../shared/components/RecoveryQuestions/RecoveryQuestions.jsx';
import { useRecoveryQuestions } from '../../../../hooks/useRecoveryQuestions.js';
import { messageOf } from '../../utils/messageOf.js';

/** @typedef {import('react').SyntheticEvent<HTMLFormElement>} FormEvent */

/**
 * Set or change the security questions used to reset a forgotten password.
 */
export function RecoveryCard() {
  const { sets, error: setsError } = useRecoveryQuestions();
  const [choices, setChoices] = useState(emptyChoices);
  const [configured, setConfigured] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    getRecovery()
      .then((body) => {
        if (!active || body.questions.length === 0) return;
        setConfigured(true);
        const questions = /** @type {number[]} */ (body.questions);
        setChoices(questions.map((question) => ({ question, answer: '' })));
      })
      .catch((err) => active && setError(messageOf(err)));
    return () => {
      active = false;
    };
  }, []);

  /** @param {FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setSaved(false);
    setBusy(true);
    try {
      await setRecovery(choices);
      setConfigured(true);
      setSaved(true);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      className="profile-card profile-card-wide"
      aria-labelledby="recovery-title"
      onSubmit={submit}
    >
      <h2 id="recovery-title" className="profile-card-title">
        Security questions
      </h2>
      <p className="muted">
        {configured
          ? 'Your questions are set. Enter the answers again to change them.'
          : 'Not set up yet. Add them so you can reset your password if you forget it.'}
      </p>
      {sets.length > 0 && (
        <RecoveryQuestions
          sets={sets}
          value={choices}
          onChange={(next) => {
            setChoices(next);
            setSaved(false);
          }}
        />
      )}
      {(error || setsError) && (
        <p className="login-error" role="alert">
          {error || setsError}
        </p>
      )}
      <div className="profile-actions">
        <button type="submit" className="login-submit profile-save" disabled={busy}>
          Save questions
        </button>
        {saved && (
          <p className="profile-saved" role="status">
            Security questions saved
          </p>
        )}
      </div>
    </form>
  );
}

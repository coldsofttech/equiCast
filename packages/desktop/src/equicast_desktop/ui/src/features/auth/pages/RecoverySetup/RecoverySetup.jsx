import { useState } from 'react';
import { setRecovery } from '../../../../api/users/index.js';
import {
  RecoveryQuestions,
  emptyChoices,
} from '../../../../shared/components/RecoveryQuestions/RecoveryQuestions.jsx';
import { useRecoveryQuestions } from '../../../../hooks/useRecoveryQuestions.js';

/**
 * Shown inside the app, in place of every page, until an account without questions sets them.
 * @param {{ user: { id: number }, onDone: () => void }} props
 */
export function RecoverySetup({ user, onDone }) {
  const { sets, error: setsError } = useRecoveryQuestions();
  const [choices, setChoices] = useState(emptyChoices);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  /** @param {{ preventDefault: () => void }} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await setRecovery(user.id, choices);
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  return (
    <section className="profile" aria-labelledby="recovery-setup-title">
      <h2 className="eyebrow">Security</h2>
      <h1 id="recovery-setup-title" className="page-title">
        Set your security questions
      </h1>
      <p className="muted">
        Choose and answer three questions before you continue. You will need them to reset your
        password if you forget it.
      </p>
      <form className="profile-card" onSubmit={submit}>
        {sets.length > 0 && <RecoveryQuestions sets={sets} value={choices} onChange={setChoices} />}
        {(error || setsError) && (
          <p className="login-error" role="alert">
            {error || setsError}
          </p>
        )}
        <div className="profile-actions">
          <button
            type="submit"
            className="login-submit profile-save"
            disabled={busy || sets.length === 0}
          >
            Save and continue
          </button>
        </div>
      </form>
    </section>
  );
}

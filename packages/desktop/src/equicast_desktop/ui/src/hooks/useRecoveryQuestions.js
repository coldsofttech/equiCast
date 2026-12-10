import { useEffect, useState } from 'react';
import { recoveryQuestions } from '../api/auth/index.js';

/** Loads the 3 sets of security questions once. */
export function useRecoveryQuestions() {
  const [sets, setSets] = useState(/** @type {string[][]} */ ([]));
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    recoveryQuestions()
      .then((body) => active && setSets(body.sets))
      .catch((err) => active && setError(err.message));
    return () => {
      active = false;
    };
  }, []);
  return { sets, error };
}

import './RecoveryQuestions.css';
import { useEffect, useState } from 'react';
import { recoveryQuestions } from '../../api/api.js';

/** One empty choice per question set, each on its first question. */
export const emptyChoices = () => [0, 1, 2].map(() => ({ question: 0, answer: '' }));

/** Loads the 3 sets of security questions once. */
export function useRecoveryQuestions() {
  const [sets, setSets] = useState([]);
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

/** Pick one question from each set and answer it. Answers ignore case but not punctuation. */
export function RecoveryQuestions({ sets, value, onChange }) {
  const update = (index, patch) =>
    onChange(value.map((choice, i) => (i === index ? { ...choice, ...patch } : choice)));

  return (
    <fieldset className="recovery">
      <legend>Security questions</legend>
      <p className="muted recovery-hint">
        Used to reset your password if you forget it. Answers ignore capital letters, but spelling and
        punctuation must match.
      </p>
      <div className="recovery-items">
      {sets.map((questions, index) => (
        <div className="recovery-item" key={index}>
          <label>
            Question {index + 1}
            <span className="login-field">
              <select
                value={value[index].question}
                onChange={(e) => update(index, { question: Number(e.target.value) })}
              >
                {questions.map((text, question) => (
                  <option key={text} value={question}>
                    {text}
                  </option>
                ))}
              </select>
            </span>
          </label>
          <label>
            Answer {index + 1}
            <span className="login-field">
              <input
                type="text"
                autoComplete="off"
                required
                maxLength={100}
                value={value[index].answer}
                onChange={(e) => update(index, { answer: e.target.value })}
              />
            </span>
          </label>
        </div>
      ))}
      </div>
    </fieldset>
  );
}

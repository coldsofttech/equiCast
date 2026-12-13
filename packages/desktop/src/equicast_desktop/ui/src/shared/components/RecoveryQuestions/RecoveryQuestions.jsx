import './RecoveryQuestions.css';
import config from '../../../config/config.json';

/** @typedef {{ question: number, answer: string }} Choice */

/** One empty choice per question set, each on its first question. */
export const emptyChoices = () =>
  Array.from({ length: config.recovery.answerCount }, () => ({ question: 0, answer: '' }));

/**
 * Pick one question from each set and answer it. Answers ignore case but not punctuation.
 * @param {{ sets: string[][], value: Choice[], onChange: (value: Choice[]) => void }} props
 */
export function RecoveryQuestions({ sets, value, onChange }) {
  /**
   * @param {number} index
   * @param {Partial<Choice>} patch
   */
  const update = (index, patch) =>
    onChange(value.map((choice, i) => (i === index ? { ...choice, ...patch } : choice)));

  return (
    <fieldset className="recovery">
      <legend>Security questions</legend>
      <p className="muted recovery-hint">
        Used to reset your password if you forget it. Answers ignore capital letters, but spelling
        and punctuation must match.
      </p>
      <div className="recovery-items">
        {sets.map((questions, index) => {
          // eslint-disable-next-line security/detect-object-injection -- `index` is the position in `sets`, one choice per set
          const choice = value[index];
          return (
            <div className="recovery-item" key={index}>
              <label>
                Question {index + 1}
                <span className="login-field">
                  <select
                    value={choice.question}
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
                    maxLength={config.recovery.answerMaxLength}
                    value={choice.answer}
                    onChange={(e) => update(index, { answer: e.target.value })}
                  />
                </span>
              </label>
            </div>
          );
        })}
      </div>
    </fieldset>
  );
}

import config from '../../../../config/config.json';

/**
 * The security questions a forgotten password is verified with.
 * @param {{ prompt: string[], answers: string[], onChange: (answers: string[]) => void }} props
 */
export function RecoveryAnswers({ prompt, answers, onChange }) {
  return prompt.map((question, index) => (
    <label key={question}>
      {question}
      <span className="login-field">
        <input
          type="text"
          autoComplete="off"
          required
          maxLength={config.recovery.answerMaxLength}
          value={answers.at(index)}
          onChange={(e) => onChange(answers.map((a, i) => (i === index ? e.target.value : a)))}
        />
      </span>
    </label>
  ));
}

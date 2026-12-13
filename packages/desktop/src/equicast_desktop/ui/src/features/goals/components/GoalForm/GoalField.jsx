import { Required } from '../../../../shared/components/Required/Required.jsx';

/**
 * A labelled input of the goal form; other props go to the input.
 *
 * @param {{ label: string, onChange: (value: string) => void } &
 *   Omit<import('react').InputHTMLAttributes<HTMLInputElement>, 'onChange'>} props
 */
export function GoalField({ label, onChange, required, type = 'text', ...input }) {
  return (
    <label>
      <span>
        {label} {required && <Required />}
      </span>
      <span className="login-field">
        <input
          {...input}
          type={type}
          required={required}
          onChange={(event) => onChange(event.target.value)}
        />
      </span>
    </label>
  );
}

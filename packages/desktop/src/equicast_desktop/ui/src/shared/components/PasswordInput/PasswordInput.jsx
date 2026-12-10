import './PasswordInput.css';
import { useState } from 'react';
import { EyeIcon } from '../../../icons/glyphs/glyphs.jsx';

/**
 * A password input with an eye button that reveals or hides what was typed.
 * @param {import('react').InputHTMLAttributes<HTMLInputElement>} props
 */
export function PasswordInput(props) {
  const [shown, setShown] = useState(false);

  return (
    <span className="login-field">
      <input {...props} type={shown ? 'text' : 'password'} />
      <button
        type="button"
        className="login-reveal"
        aria-label={shown ? 'Hide password' : 'Show password'}
        aria-pressed={shown}
        onClick={() => setShown(!shown)}
      >
        <EyeIcon crossed={shown} strokeWidth={1.8} />
      </button>
    </span>
  );
}

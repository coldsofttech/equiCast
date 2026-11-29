import './PasswordInput.css';
import { useState } from 'react';

/** A password input with an eye button that reveals or hides what was typed. */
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
        <svg
          width="20"
          height="20"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
          <circle cx="12" cy="12" r="3" />
          {shown && <path d="m3 3 18 18" />}
        </svg>
      </button>
    </span>
  );
}

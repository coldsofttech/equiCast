/**
 * The Sign in / Create account switch.
 * @param {{ creating: boolean, disabled: boolean, onChoose: (mode: 'signin' | 'create') => void }} props
 */
export function LoginTabs({ creating, disabled, onChoose }) {
  return (
    <div className="login-tabs" role="tablist" aria-label="Account">
      <button
        type="button"
        role="tab"
        aria-selected={!creating}
        disabled={disabled}
        onClick={() => onChoose('signin')}
      >
        Sign in
      </button>
      <button
        type="button"
        role="tab"
        aria-selected={creating}
        disabled={disabled}
        onClick={() => onChoose('create')}
      >
        Create account
      </button>
    </div>
  );
}

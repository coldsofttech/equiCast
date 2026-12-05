/**
 * Profile tiles for choosing which account to sign in to.
 * @param {{
 *   accounts: string[],
 *   pictures: Record<string, string>,
 *   username: string,
 *   onPick: (name: string) => void,
 * }} props
 */
export function AccountPicker({ accounts, pictures, username, onPick }) {
  const pictureByName = new Map(Object.entries(pictures));
  return (
    <div className="login-profiles" role="group" aria-label="Choose an account">
      {accounts.map((name) => {
        const picture = pictureByName.get(name);
        return (
          <button
            key={name}
            type="button"
            className="login-profile"
            aria-pressed={name === username}
            onClick={() => onPick(name)}
          >
            <span
              className={picture ? 'login-avatar login-avatar-photo' : 'login-avatar'}
              aria-hidden="true"
              style={picture ? { backgroundImage: `url(${picture})` } : undefined}
            >
              {!picture && name.charAt(0).toUpperCase()}
            </span>
            <span className="login-profile-name">{name}</span>
          </button>
        );
      })}
    </div>
  );
}

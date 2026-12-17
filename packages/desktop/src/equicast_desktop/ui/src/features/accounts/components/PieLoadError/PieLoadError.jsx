import { Link } from 'react-router-dom';

/**
 * What the pie page shows when the pie itself cannot be loaded: the reason and a way back.
 *
 * @param {object} props
 * @param {string} props.message
 * @param {number} props.accountId The account to go back to.
 */
export function PieLoadError({ message, accountId }) {
  return (
    <section className="profile">
      <p className="login-error" role="alert">
        {message}
      </p>
      <Link to={`/accounts/${accountId}`}>Back to account</Link>
    </section>
  );
}

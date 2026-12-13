import './Profile.css';
import { DeleteCard } from '../../components/DeleteCard/DeleteCard.jsx';
import { DetailsCard } from '../../components/DetailsCard/DetailsCard.jsx';
import { PasswordCard } from '../../components/PasswordCard/PasswordCard.jsx';
import { RecoveryCard } from '../../components/RecoveryCard/RecoveryCard.jsx';

/** @typedef {{ id: number, username: string, currency?: string, first_name?: string, last_name?: string, picture?: string | null, screener_show_all?: boolean }} ProfileUser */

/**
 * Edit first name, last name, username and profile picture, and delete the account.
 * @param {{ user: ProfileUser, onSaved: (user: ProfileUser) => void, onDeleted: () => void }} props
 */
export function Profile({ user, onSaved, onDeleted }) {
  return (
    <section className="profile" aria-labelledby="profile-title">
      <h2 id="profile-title" className="eyebrow">
        Profile
      </h2>
      <h1 className="page-title">Your profile</h1>
      <p className="muted">Update how you appear in equiCast.</p>
      <div className="profile-layout">
        <DetailsCard user={user} onSaved={onSaved} />
        <PasswordCard />
        <RecoveryCard />
        <DeleteCard onDeleted={onDeleted} />
      </div>
    </section>
  );
}

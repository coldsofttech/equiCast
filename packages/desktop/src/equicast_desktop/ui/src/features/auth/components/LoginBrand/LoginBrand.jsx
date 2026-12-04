import { Logo } from '../../../../shared/components/Logo/Logo.jsx';

const POINTS = ['Track every account in one place', 'Set goals and watch them progress'];

/** The brand panel beside the sign-in and security question forms. */
export function LoginBrand() {
  return (
    <aside className="login-brand">
      <Logo />
      <div>
        <h2>Know where you stand, and where you&apos;re heading.</h2>
        <p>Your money, your goals and your forecast, kept on this computer.</p>
        <ul className="login-points">
          {POINTS.map((point) => (
            <li key={point}>{point}</li>
          ))}
        </ul>
      </div>
    </aside>
  );
}

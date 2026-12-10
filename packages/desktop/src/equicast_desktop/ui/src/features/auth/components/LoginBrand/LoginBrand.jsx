import './LoginBrand.css';
import { Logo } from '../../../../shared/components/Logo/Logo.jsx';

const POINTS = ['Track every account in one place', 'Set goals and watch them progress'];

const CHIPS = [
  'Stocks',
  'ETFs',
  'Dividends',
  'CAGR',
  'Forecasting',
  'Goals',
  'FX',
  'Volatility',
  'Analytics',
  'Portfolios',
];

/** The brand panel beside the sign-in and security question forms. */
export function LoginBrand() {
  return (
    <aside className="login-brand">
      <Logo />
      <div className="login-chips" aria-hidden="true">
        {CHIPS.map((chip, i) => (
          <span key={chip} className={`login-chip login-chip--${i % 3}`}>
            {chip}
          </span>
        ))}
      </div>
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

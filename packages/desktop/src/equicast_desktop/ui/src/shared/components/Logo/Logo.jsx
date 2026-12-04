import './Logo.css';
import config from '../../../config/config.json';

export function LogoMark({ size = config.logo.size }) {
  return (
    <span className="logo-mark" style={{ width: size, height: size }} aria-hidden="true">
      <svg viewBox="0 0 24 24" width="55%" height="55%" fill="currentColor">
        <rect x="4" y="13" width="3" height="7" rx="1" />
        <rect x="10.5" y="5" width="3" height="15" rx="1" />
        <rect x="17" y="9" width="3" height="11" rx="1" />
      </svg>
    </span>
  );
}

export function Logo() {
  return (
    <span className="logo">
      <LogoMark />
      <span className="logo-text">
        equi<strong>Cast</strong>
      </span>
    </span>
  );
}

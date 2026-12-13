import './Logo.css';
import config from '../../../config/config.json';

export function LogoMark({ size = config.logo.size }) {
  return (
    <span className="logo-mark" style={{ width: size, height: size }} aria-hidden="true">
      <svg viewBox="8 8 240 240" width="100%" height="100%">
        <rect className="logo-mark__ring" x="12" y="12" width="232" height="232" rx="52" />
        <rect className="logo-mark__bar-1" x="52" y="136" width="40" height="60" rx="12" />
        <rect className="logo-mark__bar-2" x="108" y="96" width="40" height="100" rx="12" />
        <rect className="logo-mark__bar-3" x="164" y="56" width="40" height="140" rx="12" />
      </svg>
    </span>
  );
}

/** @param {{ size?: number }} props Size of the mark in pixels. */
export function Logo({ size }) {
  return (
    <span className="logo">
      <LogoMark size={size} />
      <span className="logo-text">
        equi<strong>Cast</strong>
      </span>
    </span>
  );
}

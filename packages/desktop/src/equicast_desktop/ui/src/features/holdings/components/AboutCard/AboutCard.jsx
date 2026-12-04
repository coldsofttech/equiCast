import './AboutCard.css';
import { useEffect, useState } from 'react';
import {
  BsBuilding,
  BsCalendar3,
  BsGeoAlt,
  BsGlobe2,
  BsPeople,
  BsPersonBadge,
} from 'react-icons/bs';
import config from '../../../../config/config.json';
import { getProfile } from '../../../../api/instruments/index.js';
import { formatDate } from '../../../../utils/time.js';

const LONG_DESCRIPTION = config.holdings.aboutLongDescription;

/**
 * @typedef {object} Profile
 * @property {string} [country]
 * @property {string} [region]
 * @property {string} [sector]
 * @property {string} [industry]
 * @property {string} description
 * @property {{ name: string, role: string }[]} ceos
 * @property {string} [website]
 * @property {string} [address]
 * @property {number | null} [employees]
 * @property {string} [first_trade_date]
 */

/**
 * Only web links become clickable; anything else the vendor sends is shown as plain text.
 * @param {string} value
 */
const isWebLink = (value) => /^https?:\/\//i.test(value);

/**
 * @param {object} props
 * @param {import('react').ComponentType} props.icon
 * @param {string} props.label
 * @param {import('react').ReactNode} props.children
 */
function Fact({ icon: FactIcon, label, children }) {
  return (
    <div className="about-fact">
      <dt>
        <span className="about-fact-icon" aria-hidden="true">
          <FactIcon />
        </span>
        {label}
      </dt>
      <dd>{children}</dd>
    </div>
  );
}

/**
 * What the company does and who is behind it. Loads on its own.
 * @param {{ symbol: string }} props
 */
export function AboutCard({ symbol }) {
  // Keyed on the symbol so a new instrument starts from a clean slate.
  return <AboutProfile key={symbol} symbol={symbol} />;
}

/** @param {{ symbol: string }} props */
function AboutProfile({ symbol }) {
  const [profile, setProfile] = useState(/** @type {Profile | null} */ (null));
  const [error, setError] = useState('');
  const [open, setOpen] = useState(false);

  useEffect(() => {
    let current = true;
    getProfile(symbol)
      .then((body) => {
        if (current) setProfile(body);
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  const location = profile
    ? [profile.country, profile.region && profile.region !== profile.country ? profile.region : '']
        .filter(Boolean)
        .join(' · ')
    : '';
  const long = profile ? profile.description.length > LONG_DESCRIPTION : false;

  return (
    <section className="about-card" aria-labelledby="about-title" aria-busy={!profile && !error}>
      <h2 id="about-title" className="cagr-title">
        About
      </h2>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!profile && !error && (
        <div className="cagr-skeleton" role="status">
          <span className="visually-hidden">Loading company profile…</span>
          <span className="cagr-skeleton-row" />
          <span className="cagr-skeleton-row" />
          <span className="cagr-skeleton-row" />
        </div>
      )}
      {profile && (
        <>
          {(profile.sector || profile.industry) && (
            <p className="about-tags">
              {profile.sector && <span className="chip">{profile.sector}</span>}
              {profile.industry && <span className="chip chip-soft">{profile.industry}</span>}
            </p>
          )}
          {profile.description && (
            <div>
              <p
                id="about-description"
                className="about-description"
                data-clamped={long && !open}
              >
                {profile.description}
              </p>
              {long && (
                <button
                  type="button"
                  className="link-button stats-toggle"
                  aria-expanded={open}
                  aria-controls="about-description"
                  onClick={() => setOpen(!open)}
                >
                  {open ? 'Show less' : 'Show more'}
                </button>
              )}
            </div>
          )}
          <dl className="about-facts">
            {profile.ceos.length > 0 && (
              <Fact icon={BsPersonBadge} label={profile.ceos.length > 1 ? 'CEOs' : 'CEO'}>
                {profile.ceos.map((ceo) => `${ceo.name.replace(/\s+/g, ' ')} (${ceo.role})`).join(', ')}
              </Fact>
            )}
            {profile.website && (
              <Fact icon={BsGlobe2} label="Website">
                {isWebLink(profile.website) ? (
                  <a href={profile.website} target="_blank" rel="noopener noreferrer">
                    {profile.website.replace(/^https?:\/\//i, '').replace(/\/$/, '')}
                  </a>
                ) : (
                  profile.website
                )}
              </Fact>
            )}
            {profile.address && (
              <Fact icon={BsBuilding} label="Address">
                {profile.address}
              </Fact>
            )}
            {location && (
              <Fact icon={BsGeoAlt} label="Country">
                {location}
              </Fact>
            )}
            {profile.employees != null && (
              <Fact icon={BsPeople} label="Full-time employees">
                {profile.employees.toLocaleString()}
              </Fact>
            )}
            {profile.first_trade_date && (
              <Fact icon={BsCalendar3} label="First traded">
                {formatDate(profile.first_trade_date)}
              </Fact>
            )}
          </dl>
        </>
      )}
    </section>
  );
}

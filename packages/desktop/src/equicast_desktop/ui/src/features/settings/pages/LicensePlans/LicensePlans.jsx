import '../Settings/Settings.css';
import './LicensePlans.css';
import { useEffect, useRef } from 'react';
import { BsCheckLg, BsDashLg } from 'react-icons/bs';
import config from '../../../../config/config.json';

const { validity, features } = config.license.plans;
const PLANS = [
  { id: 'free', name: 'Free' },
  { id: 'trial', name: 'Trial' },
  { id: 'pro', name: 'Pro' },
];

/**
 * What Free, Trial and Pro each include, side by side.
 * @param {object} props
 * @param {() => void} [props.onBack] Given before sign-in, when there is no dock to go back with.
 */
export function LicensePlans({ onBack }) {
  const title = useRef(null);
  // Brings the top of the page into view and tells screen readers it has changed.
  useEffect(() => title.current.focus(), []);
  return (
    <section className="profile" aria-labelledby="license-plans-title">
      <h2 className="eyebrow">App settings</h2>
      <div className="settings-heading">
        <h1 id="license-plans-title" className="page-title" ref={title} tabIndex={-1}>
          Compare plans
        </h1>
        {onBack && (
          <button type="button" className="profile-link profile-back" onClick={onBack}>
            <span aria-hidden="true">←</span> Back
          </button>
        )}
      </div>
      <p className="muted">What each plan includes, side by side.</p>
      <div className="profile-card license-plans">
        <table aria-labelledby="license-plans-title">
          <thead>
            <tr>
              <th scope="col">Feature</th>
              {PLANS.map(({ id, name }) => (
                <th key={id} scope="col">
                  {name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {features.map(({ feature, free }) => (
              <tr key={feature}>
                <th scope="row">{feature}</th>
                {PLANS.map(({ id }) => {
                  const included = free || id !== 'free';
                  const Mark = included ? BsCheckLg : BsDashLg;
                  return (
                    <td key={id} className={included ? 'license-plans__yes' : undefined}>
                      <Mark aria-hidden="true" />
                      <span className="visually-hidden">
                        {included ? 'Included' : 'Not included'}
                      </span>
                    </td>
                  );
                })}
              </tr>
            ))}
            <tr>
              <th scope="row">Valid for</th>
              <td>No expiry</td>
              <td>{validity.trial}</td>
              <td>{validity.pro}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  );
}

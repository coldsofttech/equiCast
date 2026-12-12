import { BsCheckLg } from 'react-icons/bs';
import config from '../../../../config/config.json';

const { validity, features } = config.license.plans;
const validityByType = new Map(Object.entries(validity));

/**
 * The basics of one license type, with a way to the full comparison.
 * @param {object} props
 * @param {string} props.type
 * @param {() => void} props.onShowMore
 */
export function LicensePlanSummary({ type, onShowMore }) {
  const validFor = validityByType.get(type);
  if (!validFor) return null;
  return (
    <div className="license-plan">
      <div className="license-plan__heading">
        <p>Valid for {validFor}. Everything in Free, plus:</p>
        <button type="button" className="profile-link" onClick={onShowMore}>
          Show more
        </button>
      </div>
      <ul>
        {features
          .filter((row) => !row.free)
          .map(({ feature }) => (
            <li key={feature}>
              <BsCheckLg aria-hidden="true" />
              {feature}
            </li>
          ))}
      </ul>
    </div>
  );
}

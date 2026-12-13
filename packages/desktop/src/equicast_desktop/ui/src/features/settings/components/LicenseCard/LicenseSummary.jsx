const TYPES = { trial: 'Trial', pro: 'Pro' };
const DAY_MS = 24 * 60 * 60 * 1000;

/** @param {object} license The license status from the API. */
function statusOf(license) {
  if (license.active) return 'Active';
  if (!license.status) return 'No license';
  return license.status.replaceAll('_', ' ').replace(/^./, (first) => first.toUpperCase());
}

/** @param {string | null | undefined} expires */
function expiryOf(expires) {
  if (!expires) return { date: '—', left: '' };
  const end = new Date(expires);
  const days = Math.ceil((end.getTime() - Date.now()) / DAY_MS);
  const left = days > 0 ? `${days} ${days === 1 ? 'day' : 'days'} left` : 'Ended';
  return { date: end.toLocaleDateString(undefined, { dateStyle: 'medium' }), left };
}

/**
 * The plan, its state and when it ends, at a glance.
 * @param {object} props
 * @param {object} props.license The license status from the API.
 */
export function LicenseSummary({ license }) {
  const expiry = expiryOf(license.expires);
  const tiles = [
    { label: 'Plan', value: TYPES[license.type] ?? 'Free' },
    { label: 'Status', value: statusOf(license) },
    { label: 'Expires', value: expiry.date, note: expiry.left },
  ];
  return (
    <dl className="license-tiles">
      {tiles.map(({ label, value, note }) => (
        <div key={label} className="license-tile">
          <dt>{label}</dt>
          <dd>
            {value}
            {note && <span className="license-tile-note">{note}</span>}
          </dd>
        </div>
      ))}
    </dl>
  );
}

import { Link } from 'react-router-dom';
import { isSlimCards } from '../../../utils/cardStyle.js';
import { InstrumentIcon, TypeBadge } from '../InstrumentLabel/InstrumentLabel.jsx';

/**
 * One position as a card: the instrument, its quantity and its value. Used by an account's
 * holdings and by a pie's, which add their own lines under the figures.
 *
 * @param {object} props
 * @param {string} props.ticker
 * @param {string} [props.name]
 * @param {string} [props.instrumentType]
 * @param {string} [props.iconUrl]
 * @param {number} props.quantity
 * @param {import('react').ReactNode} [props.detail] Shown after the quantity, after a dot.
 * @param {boolean} [props.delisted] Whether the market has no usable data for it.
 * @param {string} props.value The value, already formatted or masked.
 * Shown as one slim row (name, ticker, quantity, value and the first line under it) when the
 * user chose the slim holding card style.
 * @param {import('react').ReactNode} props.children The lines shown under the value.
 */
export function HoldingCard({
  ticker,
  name = '',
  instrumentType = '',
  iconUrl = '',
  quantity,
  detail = null,
  delisted = false,
  value,
  children,
}) {
  const link = (
    <Link
      className="holding-link"
      to={`/holdings/${encodeURIComponent(ticker)}`}
      aria-label={`${ticker} holding details`}
    >
      <strong>{ticker}</strong>
    </Link>
  );
  if (isSlimCards()) {
    return (
      <li className="profile-card holding-slim">
        <span className="instrument-name holding-slim-name">
          <InstrumentIcon url={iconUrl} symbol={ticker} type={instrumentType} />
          {link}
          {delisted && (
            <span className="chip" title="No market data is available, so it is valued at cost.">
              Delisted
            </span>
          )}
        </span>
        <span className="muted holding-slim-count">{quantity}</span>
        <strong className="holding-slim-value">{value}</strong>
        <span className="holding-slim-change">{children}</span>
      </li>
    );
  }
  return (
    <li className="profile-card holding-item holding-position">
      <span className="holding-main">
        <span className="instrument-name">
          <InstrumentIcon url={iconUrl} symbol={ticker} type={instrumentType} />
          <span className="muted holding-name">{name || ticker}</span>
          <TypeBadge type={instrumentType} />
          {delisted && (
            <span className="chip" title="No market data is available, so it is valued at cost.">
              Delisted
            </span>
          )}
        </span>
        <span className="muted">
          {quantity} {quantity === 1 ? 'share' : 'shares'} · {link}
          {detail && <> · {detail}</>}
        </span>
      </span>
      <span className="holding-figures">
        <strong>{value}</strong>
        {children}
      </span>
    </li>
  );
}

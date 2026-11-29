import './LivePrice.css';
/** The price with its currency symbol (for example $358.54), or plain when the code is unknown. */
function money(value, currency) {
  try {
    return value.toLocaleString(undefined, {
      style: 'currency',
      currency,
      currencyDisplay: 'narrowSymbol',
    });
  } catch {
    return value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
}

/** The latest price with its change since the previous close, and when it was fetched. */
export function LivePrice({ quote, compact = false }) {
  if (!quote) return null;
  const change = quote.change_percent;
  const up = change != null && change >= 0;
  const time = quote.updated
    ? new Date(quote.updated).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : '';
  return (
    <div className="live-price" role="status" aria-label="Live price">
      <span className="live-price-value">{money(quote.price, quote.currency)}</span>
      {change != null && (
        <span className={up ? 'live-price-up' : 'live-price-down'}>
          {up ? '▲' : '▼'} {Math.abs(change * 100).toFixed(2)}%
        </span>
      )}
      {time && !compact && <span className="muted live-price-time">Updated {time}</span>}
    </div>
  );
}

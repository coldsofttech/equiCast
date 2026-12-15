import { useState } from 'react';
import { useLocation } from 'react-router-dom';
import './DelistedNotice.css';

/**
 * Tells the user, right after an import, which holdings the market has no data for. It reads the
 * tickers from the navigation state the import sets, and shows nothing when there are none.
 */
export function DelistedNotice() {
  const { state } = useLocation();
  const [closed, setClosed] = useState(false);
  const tickers = Array.isArray(state?.delisted) ? state.delisted : [];
  if (closed || tickers.length === 0) return null;
  const count = tickers.length;
  return (
    <div className="delisted-notice" role="status">
      <p>
        <strong>
          {count} {count === 1 ? 'holding has' : 'holdings have'} no market data
        </strong>{' '}
        ({tickers.join(', ')}). {count === 1 ? 'It is' : 'They are'} likely delisted, so{' '}
        {count === 1 ? 'it is' : 'they are'} kept and valued at cost.
      </p>
      <button type="button" className="link-button" onClick={() => setClosed(true)}>
        Dismiss
      </button>
    </div>
  );
}

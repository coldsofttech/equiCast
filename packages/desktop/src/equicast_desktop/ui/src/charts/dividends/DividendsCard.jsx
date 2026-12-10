import './DividendsCard.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import { getDividends } from '../../api/instruments/index.js';
import config from '../../config/config.json';
import { Drawer } from '../../shared/components/Drawer/Drawer.jsx';
import { AllDividends } from './helpers/AllDividends.jsx';
import { Amount } from './helpers/Amount.jsx';
import { longDate, valuation } from './helpers/dividends.js';

const { tileMin: TILE_MIN, tileGap: TILE_GAP, minTiles: MIN_TILES } = config.charts.dividends;
/** @typedef {import('./helpers/dividends.js').Payment} Payment */

/** @type {Payment[]} */
const NO_PAYMENTS = [];

/**
 * The latest dividends as cards, as many as fit the width (never fewer than three), and See all
 * for the whole record. Each payment is valued at the exchange rate of its own day. Loads on its
 * own, and is left out altogether for an instrument that has paid nothing.
 */
export function DividendsCard(
  /** @type {{ symbol: string, currency?: string }} */ { symbol, currency = 'GBP' },
) {
  // Results are keyed by what was asked for, so a change shows nothing stale without resetting in the effect.
  const [result, setResult] = useState(
    /** @type {{ key: string | null, payments: Payment[] | null, error: string }} */ ({
      key: null,
      payments: null,
      error: '',
    }),
  );
  const requestKey = `${symbol}:${currency}`;
  const settled = result.key === requestKey;
  const payments = settled ? result.payments : null;
  const error = settled ? result.error : '';
  const [open, setOpen] = useState(false);
  const [tiles, setTiles] = useState(MIN_TILES);
  const bodyRef = useRef(null);

  useEffect(() => {
    let current = true;
    getDividends(symbol, currency)
      .then((body) => {
        if (current) setResult({ key: requestKey, payments: body.payments, error: '' });
      })
      .catch((err) => {
        if (current) setResult({ key: requestKey, payments: null, error: err.message });
      });
    return () => {
      current = false;
    };
  }, [symbol, currency, requestKey]);

  const list = payments ?? NO_PAYMENTS;
  const hasPayments = list.length > 0;

  // Only while the card is on screen: it renders nothing until there is something to show.
  useEffect(() => {
    const body = bodyRef.current;
    if (!body || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(([entry]) => {
      const width = entry.contentRect.width;
      setTiles(Math.max(MIN_TILES, Math.floor((width + TILE_GAP) / (TILE_MIN + TILE_GAP))));
    });
    observer.observe(body);
    return () => observer.disconnect();
  }, [hasPayments]);

  const worth = useMemo(() => valuation(list, currency), [list, currency]);

  if (!error && !hasPayments) return null;

  return (
    <>
      <section className="dividends-card" aria-labelledby="dividends-title">
        <div className="stats-head">
          <h2 id="dividends-title" className="cagr-title">
            Dividends
          </h2>
          {hasPayments && list.length > tiles && (
            <button
              type="button"
              className="link-button stats-toggle"
              onClick={() => setOpen(true)}
            >
              See all ({list.length})
            </button>
          )}
        </div>
        {error && (
          <p className="login-error" role="alert">
            {error}
          </p>
        )}
        {hasPayments && (
          <div
            ref={bodyRef}
            className="dividends-body"
            style={/** @type {import('react').CSSProperties} */ ({ '--tiles': tiles })}
          >
            <ul className="dividends-grid-tiles">
              {[...list]
                .reverse()
                .slice(0, tiles)
                .map((payment) => (
                  <li key={payment.date} className="dividends-tile">
                    <span className="dividends-amount">
                      <Amount payment={payment} worth={worth} />
                    </span>
                    <span className="dividends-label">Ex-dividend date</span>
                    <time dateTime={payment.date} className="dividends-date">
                      {longDate(payment.date)}
                    </time>
                  </li>
                ))}
            </ul>
          </div>
        )}
      </section>
      {/* Outside the card, like the news drawer: its entrance animation would anchor the drawer. */}
      <Drawer open={open} title="Dividends" onClose={() => setOpen(false)}>
        {hasPayments && <AllDividends payments={list} currency={currency} />}
      </Drawer>
    </>
  );
}

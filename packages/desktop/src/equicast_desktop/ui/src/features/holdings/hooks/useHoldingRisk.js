import { useEffect, useState } from 'react';
import { getStats } from '../../../api/instruments/index.js';

/** @typedef {import('../../../shared/components/RiskDetails/RiskDetails.jsx').Risk} Risk */

/**
 * The risk of one instrument, or null while it loads or when there is none to show.
 * @param {string} symbol A ticker.
 * @returns {Risk | null}
 */
export function useHoldingRisk(symbol) {
  // Tagged with its symbol so the last instrument's risk is never shown on the next one.
  const [loaded, setLoaded] = useState(
    /** @type {{ symbol: string, risk: Risk | null } | null} */ (null),
  );

  useEffect(() => {
    let active = true;
    getStats(symbol)
      .then((stats) => {
        if (active) setLoaded({ symbol, risk: stats.risk ?? null });
      })
      // The Stats card reports the failure; the header just goes without a chip.
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [symbol]);

  return loaded?.symbol === symbol ? loaded.risk : null;
}

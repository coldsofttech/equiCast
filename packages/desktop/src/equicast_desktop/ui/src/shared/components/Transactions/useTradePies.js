import { useEffect, useState } from 'react';

import { listHoldings, listPies } from '../../../api/accounts/index.js';

const NONE = { pies: undefined, defaultPie: 0, missing: undefined };

const same = (a, b) => String(a).toUpperCase() === String(b).toUpperCase();

/**
 * Where a trade of a ticker can go in an account, and where it starts: the account when it holds
 * shares itself, else the first pie holding the ticker.
 * @param {number | undefined} accountId
 * @param {string | undefined} symbol The ticker, or undefined when nothing needs looking up.
 * @returns {{ pies?: { id: number, name: string }[], defaultPie: number,
 *   missing?: { ticker: string, name?: string, exchange?: string, instrument_type?: string,
 *   website?: string } }} `missing` describes the holding to create before a trade can go on the
 *   account, when only a pie has the ticker.
 */
export function useTradePies(accountId, symbol) {
  const [found, setFound] = useState({ key: '', value: NONE });
  const key = accountId !== undefined && symbol ? `${accountId}:${symbol}` : '';

  useEffect(() => {
    if (!key) return undefined;
    let current = true;
    Promise.all([listHoldings(accountId), listPies(accountId)])
      .then(([holdings, pies]) => {
        if (!current || !Array.isArray(holdings) || !Array.isArray(pies) || !pies.length) return;
        const direct = holdings.find((own) => same(own.ticker, symbol));
        const holds = (pie) => pie.holdings?.find((own) => same(own.symbol, symbol));
        const pie = pies.find(holds);
        const inPie = pie && holds(pie);
        setFound({
          key,
          value: {
            pies: pies.map(({ id, name }) => ({ id, name })),
            defaultPie: direct?.quantity > 0 ? 0 : (pie?.id ?? 0),
            missing:
              !direct && inPie
                ? {
                    ticker: inPie.symbol,
                    name: inPie.name,
                    exchange: inPie.exchange,
                    instrument_type: inPie.instrument_type,
                    website: inPie.website,
                  }
                : undefined,
          },
        });
      })
      .catch(() => {
        // Without the list the trade goes on the account, which creates the holding if needed.
      });
    return () => {
      current = false;
    };
  }, [key, accountId, symbol]);

  return found.key === key ? found.value : NONE;
}

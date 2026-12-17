import { useCallback, useEffect, useState } from 'react';
import {
  getAccountValueHistory,
  getAccountValueIntraday,
  listAccounts,
} from '../../../../api/accounts/index.js';
import { ValueChart } from '../../../../charts/value/ValueChart.jsx';

/**
 * An account's value over time against what it cost, which can be compared with another account
 * as a percentage return.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number, default_period?: string }} props.user
 * @param {number} props.accountId
 * @param {string} props.accountName
 * @param {() => void} [props.onSettled] Called once the chart's daily history has arrived or failed.
 */
export function AccountValueChart({ user, accountId, accountName, onSettled }) {
  const [compareItems, setCompareItems] = useState(
    /** @type {{ id: string, label: string, group: string, icon: string | null }[]} */ ([]),
  );

  useEffect(() => {
    let current = true;
    listAccounts()
      .then((accounts) => {
        if (!current) return;
        setCompareItems(
          accounts
            .filter((/** @type {{ id: number }} */ account) => account.id !== accountId)
            .map(
              (
                /** @type {{ id: number, name: string, icon: string | null, account_type: string }} */ account,
              ) => ({
                id: String(account.id),
                label: account.name,
                icon: account.icon ?? null,
                group: account.account_type,
              }),
            ),
        );
      })
      .catch(() => {
        // Without the list the chart simply offers no comparison.
        if (current) setCompareItems([]);
      });
    return () => {
      current = false;
    };
  }, [accountId]);

  const loadDaily = useCallback(() => getAccountValueHistory(accountId), [accountId]);
  const loadIntraday = useCallback(
    (/** @type {'5m' | '1h'} */ interval) => getAccountValueIntraday(accountId, interval),
    [accountId],
  );
  const loadCompare = useCallback(
    (/** @type {string} */ id) => getAccountValueHistory(Number(id)),
    [],
  );

  return (
    <ValueChart
      key={accountId}
      name={accountName}
      noun="account"
      currency={user.currency || 'GBP'}
      loadDaily={loadDaily}
      loadIntraday={loadIntraday}
      compareItems={compareItems}
      loadCompare={loadCompare}
      refreshMinutes={user.live_refresh_minutes ?? 5}
      defaultPeriod={user.default_period ?? 'MAX'}
      onSettled={onSettled}
    />
  );
}

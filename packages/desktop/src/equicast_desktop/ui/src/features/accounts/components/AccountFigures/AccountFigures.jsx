import { getAccountMetricDetails } from '../../../../api/accounts/index.js';
import { ChartSkeleton } from '../../../../charts/value/helpers/ChartSkeleton.jsx';
import { usePricedFetch } from '../../hooks/usePricedFetch.js';
import { AccountMetricDetails } from '../AccountMetricDetails/AccountMetricDetails.jsx';
import { AccountMetrics } from '../AccountMetrics/AccountMetrics.jsx';
import { AccountValueChart } from '../AccountValueChart/AccountValueChart.jsx';

/**
 * The account's headline figures (loaded by the page, which shares them with its sticky header), its
 * highlights and its value chart, each from its own call and all asked for at once, so each appears
 * as soon as its own answer arrives. Mount it again (change its `key`) to load them all again.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number, default_period?: string }} props.user
 * @param {number} props.accountId
 * @param {string} props.name
 * @param {import('../../hooks/usePricedFetch.js').PricedState<any>} props.metrics The headline figures.
 * @param {import('../../hooks/useAccountToday.js').AccountToday | null} props.today
 * @param {boolean} props.showChart Whether the account has anything to chart.
 * @param {boolean} [props.loadingChart] Whether the holdings are still loading, so a placeholder
 *   stands in for a chart the account may turn out to have.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 * @param {() => void} [props.onChartSettled] Called once the value chart's history has arrived or failed.
 */
export function AccountFigures({
  user,
  accountId,
  name,
  metrics,
  today,
  showChart,
  loadingChart = false,
  hidden,
  money,
  onChartSettled,
}) {
  const details = usePricedFetch(accountId, getAccountMetricDetails);
  return (
    <>
      <AccountMetrics
        state={metrics}
        currency={user.currency || 'GBP'}
        hidden={hidden}
        today={today}
      />
      <AccountMetricDetails state={details} hidden={hidden} money={money} />
      {!showChart && loadingChart && <ChartSkeleton />}
      {showChart && (
        <AccountValueChart
          user={user}
          accountId={accountId}
          accountName={name}
          onSettled={onChartSettled}
        />
      )}
    </>
  );
}

import { useCallback } from 'react';
import { getPieMetricDetails } from '../../../../api/accounts/index.js';
import { ChartSkeleton } from '../../../../charts/value/helpers/ChartSkeleton.jsx';
import { usePricedFetch } from '../../hooks/usePricedFetch.js';
import { AccountMetricDetails } from '../AccountMetricDetails/AccountMetricDetails.jsx';
import { AccountMetrics } from '../AccountMetrics/AccountMetrics.jsx';
import { PieValueChart } from '../PieValueChart/PieValueChart.jsx';

/**
 * The pie's headline figures (loaded by the page, which shares them with its sticky header), its
 * highlights and its value chart, each from its own call and all asked for at once, so each
 * appears as soon as its own answer arrives. Mount it again (change its `key`) to load them again.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number, default_period?: string }} props.user
 * @param {number} props.accountId
 * @param {number} props.pieId
 * @param {string} props.name
 * @param {import('../../hooks/usePricedFetch.js').PricedState<any>} props.metrics The headline figures.
 * @param {import('../../hooks/usePieToday.js').PieToday | null} props.today
 * @param {boolean} props.showChart Whether the pie has anything to chart.
 * @param {boolean} [props.loadingChart] Whether it is not yet known if there is, so a placeholder
 *   stands in for a chart the pie may turn out to have.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 * @param {() => void} [props.onChartSettled] Called once the chart's history has arrived or failed.
 */
export function PieFigures({
  user,
  accountId,
  pieId,
  name,
  metrics,
  today,
  showChart,
  loadingChart = false,
  hidden,
  money,
  onChartSettled,
}) {
  const load = useCallback(
    (/** @type {number} */ id) => getPieMetricDetails(accountId, id),
    [accountId],
  );
  const details = usePricedFetch(pieId, load);
  return (
    <>
      <AccountMetrics
        state={metrics}
        currency={user.currency || 'GBP'}
        hidden={hidden}
        today={today}
      />
      <AccountMetricDetails pie state={details} hidden={hidden} money={money} />
      {!showChart && loadingChart && <ChartSkeleton />}
      {showChart && (
        <PieValueChart
          user={user}
          accountId={accountId}
          pieId={pieId}
          pieName={name}
          onSettled={onChartSettled}
        />
      )}
    </>
  );
}

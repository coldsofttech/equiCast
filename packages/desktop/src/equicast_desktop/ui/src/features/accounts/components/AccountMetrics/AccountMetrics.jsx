import { SummaryStrip } from '../../../../shared/components/SummaryStrip/SummaryStrip.jsx';
import { metricsItems } from '../../utils/metricsItems.js';
import { MetricsSkeleton } from '../MetricsSkeleton/MetricsSkeleton.jsx';

/**
 * The account's value, invested, holdings count, profit or loss and income, with a skeleton until
 * they load. Profit or loss reads "Loading…" while some price is still on its way.
 *
 * @param {object} props
 * @param {import('../../hooks/usePricedFetch.js').PricedState<any>} props.state
 * @param {string} props.currency
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {import('../../hooks/useAccountToday.js').AccountToday | null} props.today
 */
export function AccountMetrics({ state, currency, hidden, today }) {
  const { data, error, gaveUp } = state;
  if (error) {
    return (
      <p className="login-error" role="alert">
        {error}
      </p>
    );
  }
  if (!data) return <MetricsSkeleton kind="figures" label="Loading figures…" />;
  const pricing = data.unpriced_count > 0 && !gaveUp;
  return <SummaryStrip compact items={metricsItems(data, pricing, currency, hidden, today)} />;
}

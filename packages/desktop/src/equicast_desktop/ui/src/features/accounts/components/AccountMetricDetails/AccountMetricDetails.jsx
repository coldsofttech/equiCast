import { AccountHighlights } from '../AccountHighlights/AccountHighlights.jsx';
import { MetricsSkeleton } from '../MetricsSkeleton/MetricsSkeleton.jsx';

/**
 * The pie and direct holding counts, best and worst, largest weight, and realised and unrealised
 * profit, with a skeleton until they load. A failed load shows nothing, as the figures above
 * already report errors.
 *
 * @param {object} props
 * @param {import('../../hooks/usePricedFetch.js').PricedState<any>} props.state
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 */
export function AccountMetricDetails({ state, hidden, money }) {
  const { data, error } = state;
  if (error) return null;
  if (!data) return <MetricsSkeleton kind="highlights" label="Loading highlights…" />;
  const stats = {
    pies: data.pies_count,
    direct: data.direct_count,
    best: data.best ?? undefined,
    worst: data.worst ?? undefined,
    bestPie: data.best_pie ?? undefined,
    worstPie: data.worst_pie ?? undefined,
    top: data.top_weight ?? undefined,
    count: 0,
  };
  return (
    <AccountHighlights
      stats={stats}
      profit={data.unrealised}
      realised={data.realised}
      hidden={hidden}
      money={money}
    />
  );
}

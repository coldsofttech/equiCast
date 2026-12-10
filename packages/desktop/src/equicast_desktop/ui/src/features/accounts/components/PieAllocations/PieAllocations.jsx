import { useMemo } from 'react';
import {
  getPieAssetAllocation,
  getPieCagr,
  getPieMarketCapAllocation,
  getPieSectorAllocation,
} from '../../../../api/accounts/index.js';
import { AllocationCards } from '../AllocationCards/AllocationCards.jsx';

/**
 * How the pie's value is spread: by sector, then asset class beside market cap, then its growth.
 * @param {object} props
 * @param {number} props.accountId
 * @param {number} props.pieId
 * @param {unknown} [props.refreshKey] Reloads the allocations when it changes, e.g. the holdings.
 * @param {import('../../../../shared/components/HoldingsHeatmap/buildTiles.js').HeatmapHolding[]} [props.holdings]
 * @param {Record<string, {name: string, icon_url: string}>} [props.instruments]
 * @param {(amount: number) => string} [props.money]
 */
export function PieAllocations({ accountId, pieId, refreshKey, ...rest }) {
  const loaders = useMemo(
    () => ({
      sectors: () => getPieSectorAllocation(accountId, pieId),
      assets: () => getPieAssetAllocation(accountId, pieId),
      caps: () => getPieMarketCapAllocation(accountId, pieId),
      cagr: () => getPieCagr(accountId, pieId),
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `refreshKey` reloads them with the holdings
    [accountId, pieId, refreshKey],
  );
  return <AllocationCards scope={`pie-${pieId}`} subject="pie" loaders={loaders} {...rest} />;
}

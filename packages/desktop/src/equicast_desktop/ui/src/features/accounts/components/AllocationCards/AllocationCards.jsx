import './AllocationCards.css';
import { useEffect, useState } from 'react';
import { CagrCard } from '../../../../charts/cagr/CagrCard.jsx';
import { useRefreshSignal } from '../../../../hooks/refreshSignal.js';
import { HeatmapSection } from '../../../../shared/components/HoldingsHeatmap/HeatmapSection.jsx';
import { SectorAllocation } from '../../../../shared/components/SectorAllocation/SectorAllocation.jsx';
import { SectorBreakdown } from '../SectorBreakdown/SectorBreakdown.jsx';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').Weight} Weight */
/** @typedef {import('../../../../api/accounts/pieAllocation.js').SectorAllocationData} SectorData */

/**
 * How a pie's or an account's value is spread: by sector, then asset class beside market cap, then
 * its growth and a heatmap of its holdings. An allocation card with nothing to show is left out, and
 * so is the growth card when no shares are held.
 * @param {object} props
 * @param {string} props.scope Tells the growth card apart, such as `pie-3`.
 * @param {string} props.subject What the cards describe, such as `pie`, for the growth note.
 * @param {{
 *   sectors: () => Promise<SectorData>,
 *   assets: () => Promise<{items: Weight[]}>,
 *   caps: () => Promise<{items: Weight[]}>,
 *   cagr: () => Promise<{cagr: Record<number, number | null>}>,
 * }} props.loaders Fetches each card; they must change identity to reload.
 * @param {import('../../../../shared/components/HoldingsHeatmap/buildTiles.js').HeatmapHolding[]} [props.holdings]
 * @param {Record<string, {name: string, icon_url: string}>} [props.instruments]
 * @param {(amount: number) => string} [props.money]
 * @param {boolean} [props.heatmapReady] False holds the heatmap back behind a placeholder.
 */
export function AllocationCards({
  scope,
  subject,
  loaders,
  holdings = [],
  instruments = {},
  money = String,
  heatmapReady = true,
}) {
  const [assets, setAssets] = useState(/** @type {Weight[]} */ ([]));
  const [caps, setCaps] = useState(/** @type {Weight[]} */ ([]));
  const refresh = useRefreshSignal();

  useEffect(() => {
    let current = true;
    /**
     * @template T
     * @param {Promise<T>} request
     * @param {(value: T) => void} set
     */
    const load = (request, set) =>
      // A failed call keeps what is shown, so a glitch mends itself at the next refresh.
      request.then((value) => current && set(value)).catch(() => undefined);
    load(loaders.assets(), (a) => setAssets(a.items));
    load(loaders.caps(), (a) => setCaps(a.items));
    return () => {
      current = false;
    };
  }, [loaders, refresh]);

  return (
    <>
      <SectorBreakdown load={loaders.sectors} money={money} />
      {(assets.length > 0 || caps.length > 0) && (
        <div className="pie-allocations__row">
          {assets.length > 0 && <SectorAllocation title="Asset allocation" sectors={assets} />}
          {caps.length > 0 && <SectorAllocation title="Market cap allocation" sectors={caps} />}
        </div>
      )}
      {holdings.some((holding) => holding.quantity > 0) && (
        <CagrCard
          symbol={scope}
          load={loaders.cagr}
          note={`Compound annual growth rate over each trailing window, price return excluding dividends, blending each holding of the ${subject} by its current value.`}
        />
      )}
      <HeatmapSection
        holdings={holdings}
        instruments={instruments}
        money={money}
        ready={heatmapReady}
      />
    </>
  );
}

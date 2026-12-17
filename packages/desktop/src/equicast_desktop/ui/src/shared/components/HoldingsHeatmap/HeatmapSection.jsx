import { useMemo } from 'react';
import { request } from '../../../api/core/api.js';
import { AddonSlot } from '../AddonSlot/AddonSlot.jsx';
import { buildTiles } from './buildTiles.js';
import { HeatmapSkeleton } from './HeatmapSkeleton.jsx';
import { HoldingsHeatmap } from './HoldingsHeatmap.jsx';
import { treemap } from './treemap.js';

/**
 * The holdings heatmap, or an add-on's richer one when it is installed and licensed.
 * @param {object} props
 * @param {import('./buildTiles.js').HeatmapHolding[]} props.holdings
 * @param {Record<string, {name: string, icon_url: string}>} props.instruments
 * @param {(amount: number) => string} props.money
 * @param {boolean} [props.ready] False holds the heatmap back, behind a placeholder, until the
 *   market data it reads has been stored. It is shown straight away by default.
 */
export function HeatmapSection({ holdings, instruments, money, ready = true }) {
  const props = useMemo(
    () => ({ holdings, instruments, money, request, tools: { buildTiles, treemap } }),
    [holdings, instruments, money],
  );
  const free = <HoldingsHeatmap holdings={holdings} instruments={instruments} money={money} />;
  if (!holdings.some((holding) => (holding.value ?? 0) > 0)) return free;
  if (!ready) return <HeatmapSkeleton />;
  return <AddonSlot slot="holdings-heatmap" props={props} fallback={free} />;
}

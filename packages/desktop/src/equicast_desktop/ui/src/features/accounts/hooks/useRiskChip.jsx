import { PortfolioRiskChip } from '../components/PortfolioRiskChip/PortfolioRiskChip.jsx';
import { usePortfolioRisk } from './usePortfolioRisk.js';

/**
 * The risk chip of a pie, or of an account when no pie is given, or null when nothing is held.
 * Loaded once, so the heading and the sticky bar can both show it.
 *
 * @param {number} accountId
 * @param {number | undefined} pieId
 * @param {unknown} refreshKey A new value loads the risk again.
 * @param {{ quantity: number }[]} rows What is held.
 * @param {string} [view] `single` or `composition`.
 */
export function useRiskChip(accountId, pieId, refreshKey, rows, view) {
  const held = rows.some((row) => row.quantity > 0);
  const risk = usePortfolioRisk(accountId, pieId, held ? refreshKey : null);
  return held ? <PortfolioRiskChip {...risk} view={view} /> : null;
}

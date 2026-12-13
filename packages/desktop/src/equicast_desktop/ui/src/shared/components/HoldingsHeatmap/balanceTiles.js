import config from '../../../config/config.json';

/** The smallest share of the map a tile gets, so that it stays readable. */
const MIN_SHARE = config.heatmap.minTileShare;

/**
 * Balanced tile sizes: each follows the square root of its value, and a tile that would be too
 * small gets the minimum share while the rest share what is left.
 * @template {{value: number}} T
 * @param {T[]} tiles Priced tiles only.
 * @returns {{value: number, tile: T}[]} Largest first, `value` being the tile's share of the map.
 */
export function balanceTiles(tiles) {
  const floor = Math.min(MIN_SHARE, 1 / tiles.length);
  const sized = tiles.map((tile) => ({ tile, root: Math.sqrt(tile.value) }));
  sized.sort((a, b) => b.root - a.root);
  let count = sized.length;
  let sum = sized.reduce((total, { root }) => total + root, 0);
  const share = (root) => (root / sum) * (1 - (sized.length - count) * floor);
  while (count > 1 && share(sized[count - 1].root) < floor) {
    sum -= sized[count - 1].root;
    count -= 1;
  }
  return sized.map(({ tile, root }, i) => ({ tile, value: i < count ? share(root) : floor }));
}

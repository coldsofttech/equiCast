import { useEffect, useState } from 'react';

/** @typedef {import('../../../api/accounts/pieAllocation.js').SectorAllocationData} SectorData */

/**
 * Loads a pie's or an account's sector allocation.
 * @param {() => Promise<SectorData>} load It must change identity to reload.
 * @returns {{data: SectorData | null, failed: boolean}} Both empty while loading.
 */
export function useSectorBreakdown(load) {
  const [state, setState] = useState(
    /** @type {{load?: Function, data: SectorData | null, failed: boolean}} */ ({
      data: null,
      failed: false,
    }),
  );

  useEffect(() => {
    let current = true;
    load()
      .then((data) => current && setState({ load, data, failed: false }))
      .catch(() => current && setState({ load, data: null, failed: true }));
    return () => {
      current = false;
    };
  }, [load]);

  // An answer for another loader is stale, so it counts as still loading.
  return state.load === load ? state : { data: null, failed: false };
}

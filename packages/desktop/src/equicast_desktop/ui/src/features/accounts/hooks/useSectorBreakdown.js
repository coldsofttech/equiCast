import { useEffect, useState } from 'react';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

/** @typedef {import('../../../api/accounts/pieAllocation.js').SectorAllocationData} SectorData */

/**
 * Loads a pie's or an account's sector allocation, and again, quietly, whenever the page's refresh
 * signal goes up, keeping what is shown if that fails.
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

  const refresh = useRefreshSignal();
  useEffect(() => {
    let current = true;
    load()
      .then((data) => current && setState({ load, data, failed: false }))
      .catch(
        () =>
          current &&
          setState((was) =>
            was.load === load && was.data ? was : { load, data: null, failed: true },
          ),
      );
    return () => {
      current = false;
    };
  }, [load, refresh]);

  // An answer for another loader is stale, so it counts as still loading.
  return state.load === load ? state : { data: null, failed: false };
}

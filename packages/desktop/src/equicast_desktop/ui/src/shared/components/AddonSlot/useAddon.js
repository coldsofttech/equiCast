import { useEffect, useState } from 'react';
import { onLicenseChange } from '../../../api/license/index.js';
import { loadAddon } from './loadAddons.js';

/**
 * The add-on filling `slot`, looked up again when the license changes.
 * @param {string} slot
 */
export function useAddon(slot) {
  const [addon, setAddon] = useState(
    /** @type {import('./loadAddons.js').AddonModule | null} */ (null),
  );

  useEffect(() => {
    let current = 0;
    const refresh = () => {
      const turn = ++current;
      loadAddon(slot).then((found) => turn === current && setAddon(found));
    };
    refresh();
    const stop = onLicenseChange(refresh);
    return () => {
      current = -1;
      stop();
    };
  }, [slot]);

  return addon;
}

import { useEffect, useState } from 'react';
import { getLicense, onLicenseChange } from '../../../api/license/index.js';
import { LicenseContext } from '../../../hooks/useLicenseType.js';

/**
 * Reads the license once, follows changes to it, and shares its type with the screens inside.
 * @param {object} props
 * @param {import('react').ReactNode} props.children
 */
export function LicenseProvider({ children }) {
  const [type, setType] = useState(/** @type {'trial' | 'pro' | null} */ (null));

  useEffect(() => {
    let current = true;
    const stop = onLicenseChange((license) => {
      current = false;
      setType(license.type ?? null);
    });
    getLicense()
      .then((license) => {
        if (current) setType(license.type ?? null);
      })
      // Without an answer nothing is marked; locked parts still say so themselves.
      .catch(() => {});
    return () => {
      current = false;
      stop();
    };
  }, []);

  return <LicenseContext.Provider value={type}>{children}</LicenseContext.Provider>;
}

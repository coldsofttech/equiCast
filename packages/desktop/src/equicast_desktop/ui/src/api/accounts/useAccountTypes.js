import { useEffect, useState } from 'react';
import { settingsOptions } from '../settings/settings.js';

/** The account types (code and full name) the API offers; empty until they have loaded. */
export function useAccountTypes() {
  const [types, setTypes] = useState(/** @type {{ code: string, name: string }[]} */ ([]));

  useEffect(() => {
    let current = true;
    settingsOptions()
      .then((options) => {
        if (current) setTypes(options.account_types);
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, []);

  return types;
}

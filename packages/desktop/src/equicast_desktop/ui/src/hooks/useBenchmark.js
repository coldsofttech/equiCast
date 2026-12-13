import { useEffect, useState } from 'react';
import { getBenchmarkStatus } from '../api/benchmark/index.js';
import { onLicenseChange } from '../api/license/index.js';

/**
 * Whether a holding, pie or account may be compared with an index, asked again when the license
 * changes. False until the answer arrives, or when it cannot be had.
 */
export function useBenchmark() {
  const [available, setAvailable] = useState(false);

  useEffect(() => {
    let current = 0;
    const refresh = () => {
      const turn = ++current;
      getBenchmarkStatus()
        .then((body) => turn === current && setAvailable(body.available === true))
        .catch(() => turn === current && setAvailable(false));
    };
    refresh();
    const stop = onLicenseChange(refresh);
    return () => {
      current = -1;
      stop();
    };
  }, []);

  return available;
}

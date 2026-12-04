import { useEffect, useState } from 'react';

/**
 * Counts down the seconds a pause has left, between the updates of the status.
 *
 * @param {number} seconds
 */
export function useCountdown(seconds) {
  // The last tick, tagged with the `seconds` it counted from; a new `seconds` starts over.
  const [tick, setTick] = useState({ from: seconds, left: seconds });
  useEffect(() => {
    if (!seconds) return undefined;
    const end = Date.now() + seconds * 1000;
    const timer = setInterval(
      () =>
        setTick({ from: seconds, left: Math.max(0, Math.ceil((end - Date.now()) / 1000)) }),
      1000,
    );
    return () => clearInterval(timer);
  }, [seconds]);
  return tick.from === seconds ? tick.left : seconds;
}

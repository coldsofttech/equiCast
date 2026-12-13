import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { createFlag } from './createFlag.js';
import { useAddon } from './useAddon.js';

/**
 * A place an add-on can fill with its own screen. Until one has drawn itself, `fallback` shows.
 * @param {object} props
 * @param {string} props.slot Name of the place.
 * @param {object} props.props What the add-on is given; it is updated when this changes.
 * @param {import('react').ReactNode} [props.fallback]
 */
export function AddonSlot({ slot, props, fallback = null }) {
  const addon = useAddon(slot);
  const element = useRef(/** @type {HTMLDivElement | null} */ (null));
  const view = useRef(/** @type {{update: (p: object) => void} | null} */ (null));
  const latest = useRef(props);
  const [flag] = useState(createFlag);
  const shown = useSyncExternalStore(flag.subscribe, flag.get);

  useEffect(() => {
    latest.current = props;
    try {
      view.current?.update(props);
    } catch {
      flag.set(false);
    }
  }, [props, flag]);

  useEffect(() => {
    if (!addon || !element.current) return undefined;
    // A node of its own, so a later add-on never shares one with this one.
    const host = document.createElement('div');
    element.current.append(host);
    /** @type {{update: (p: object) => void, unmount: () => void} | null} */
    let mounted = null;
    try {
      mounted = addon.mount(host, { slot, props: latest.current });
      view.current = mounted;
      flag.set(true);
    } catch {
      flag.set(false);
    }
    return () => {
      view.current = null;
      flag.set(false);
      // Off the page at once, so it never sits beside a later one.
      host.remove();
      // Unmounted after this render, as the add-on's own React cannot unmount during ours.
      queueMicrotask(() => mounted?.unmount());
    };
  }, [addon, slot, flag]);

  return (
    <>
      <div ref={element} hidden={!shown} />
      {!shown && fallback}
    </>
  );
}

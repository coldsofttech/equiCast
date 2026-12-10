import { useEffect, useState } from 'react';
import config from '../config/config.json';
import { useMediaQuery } from './useMediaQuery.js';

const { storageKey, default: fallback } = config.theme;
const CHOICES = ['dark', 'light', 'system'];

function stored() {
  try {
    const value = localStorage.getItem(storageKey);
    return value && CHOICES.includes(value) ? value : fallback;
  } catch {
    return fallback;
  }
}

/**
 * The chosen theme (`dark`, `light` or `system`), remembered and applied to the document.
 * `system` follows the operating system and changes with it.
 *
 * @returns {[string, (theme: string) => void]}
 */
export function useTheme() {
  const [theme, setTheme] = useState(stored);
  const systemLight = useMediaQuery('(prefers-color-scheme: light)');
  const system = systemLight ? 'light' : 'dark';
  const applied = theme === 'system' ? system : theme;

  useEffect(() => {
    document.documentElement.dataset.theme = applied;
  }, [applied]);

  useEffect(() => {
    try {
      localStorage.setItem(storageKey, theme);
    } catch {
      // storage unavailable: the choice lasts for this session only
    }
  }, [theme]);

  return [theme, setTheme];
}

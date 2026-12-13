import { addonFileUrl, listAddonUis } from '../../../api/addons/index.js';
import config from '../../../config/config.json';

/**
 * What an add-on's script exports.
 * @typedef {object} AddonModule
 * @property {number} contract
 * @property {(element: HTMLElement, options: {slot: string, props: object}) =>
 *   {update: (props: object) => void, unmount: () => void}} mount
 */

/** @param {string} url An add-on's script, served by the app's own API. */
const importModule = (url) =>
  // Loading a script known only at run time is the point; `addonFileUrl` builds its address.
  // eslint-disable-next-line no-unsanitized/method
  import(/* @vite-ignore */ url);

/** @param {string} url */
function addStyle(url) {
  if (document.querySelector(`link[data-addon-style="${CSS.escape(url)}"]`)) return;
  const link = document.createElement('link');
  link.rel = 'stylesheet';
  link.href = url;
  link.dataset.addonStyle = url;
  document.head.append(link);
}

/**
 * The script of the first licensed add-on that fills `slot`, or null. One that is missing, broken
 * or built for another contract counts as absent.
 * @param {string} slot
 * @returns {Promise<AddonModule | null>}
 */
export async function loadAddon(slot, load = importModule) {
  try {
    const { items } = await listAddonUis();
    const found = items.find((item) => item.slots.includes(slot));
    if (!found) return null;
    const module = await load(addonFileUrl(found.name, found.script));
    if (module.contract !== config.addons.contract || typeof module.mount !== 'function') {
      return null;
    }
    if (found.style) addStyle(addonFileUrl(found.name, found.style));
    return module;
  } catch {
    return null;
  }
}

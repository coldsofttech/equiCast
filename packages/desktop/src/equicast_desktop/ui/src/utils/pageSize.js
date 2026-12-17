import config from '../config/config.js';

let size = config.imports.pageSize;

/** @returns {number} The rows per page chosen in the settings, which every list starts from. */
export const defaultPageSize = () => size;

/** @param {{ page_size?: number }} user Takes the signed-in user's choice, keeping the last one if it has none. */
export function rememberPageSize(user) {
  size = user.page_size ?? size;
}

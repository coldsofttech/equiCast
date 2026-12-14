/**
 * The number of entries in a CSV: its lines that are not blank, less the header.
 *
 * @param {string} content
 */
export function countEntries(content) {
  return Math.max(0, content.split(/\r?\n/).filter((line) => line.trim()).length - 1);
}

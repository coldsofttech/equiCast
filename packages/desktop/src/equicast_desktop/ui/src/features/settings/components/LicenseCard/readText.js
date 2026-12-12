/**
 * The text of a file the user chose.
 * @param {Blob} file
 * @returns {Promise<string>}
 */
export function readText(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(file);
  });
}

import config from '../../../config/config.json';

/**
 * Scales an image file down to a PNG data URL so it stays small to store.
 * @param {File} file
 * @returns {Promise<string>}
 */
export async function resizePicture(file) {
  let image;
  try {
    image = await createImageBitmap(file);
  } catch {
    throw new Error('That file is not an image we can read');
  }
  const scale = Math.min(1, config.profile.pictureSize / Math.max(image.width, image.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  const context = canvas.getContext('2d');
  if (!context) throw new Error('That file is not an image we can read');
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  return canvas.toDataURL('image/png');
}

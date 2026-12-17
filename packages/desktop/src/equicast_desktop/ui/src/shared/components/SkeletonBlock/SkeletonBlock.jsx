import './SkeletonBlock.css';

/**
 * A shimmering bar that stands in for text, a figure or a picture while it loads. It is hidden from
 * assistive technology; the surrounding region announces the loading.
 * @param {object} props
 * @param {string} [props.width] Any CSS width; the bar fills its row by default.
 * @param {string} [props.height] Any CSS height.
 * @param {string} [props.radius] Any CSS border radius.
 */
export function SkeletonBlock({ width = '100%', height = '1rem', radius = '8px' }) {
  return (
    <span
      className="skeleton-block"
      aria-hidden="true"
      style={{ width, height, borderRadius: radius }}
    />
  );
}

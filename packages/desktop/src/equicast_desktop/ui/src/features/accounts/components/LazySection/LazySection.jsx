import './LazySection.css';
import { useInView } from '../../../../hooks/useInView.js';

/**
 * Holds its content back until it is near the viewport, and keeps a placeholder of about the final
 * height meanwhile, so the page does not jump when the content arrives. Anything inside, including
 * the requests it makes, only starts then.
 *
 * @param {object} props
 * @param {'tall' | 'medium'} [props.size] How much room to keep for the content.
 * @param {import('react').ReactNode} props.children
 */
export function LazySection({ size = 'tall', children }) {
  const [ref, seen] = useInView();
  if (seen) return children;
  return <div ref={ref} className={`lazy-section lazy-section-${size}`} aria-hidden="true" />;
}

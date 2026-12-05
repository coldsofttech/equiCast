import './Drawer.css';
import { useEffect, useId, useRef } from 'react';
import { useKeyDown } from '../../../hooks/useKeyDown.js';

/**
 * A panel that slides in from the right. Closes on Escape, the backdrop or the close button.
 *
 * @param {object} props
 * @param {boolean} props.open
 * @param {string} props.title
 * @param {() => void} props.onClose
 * @param {import('react').ReactNode} [props.children]
 */
export function Drawer({ open, title, onClose, children }) {
  const titleId = useId();
  const panelRef = useRef(/** @type {HTMLElement | null} */ (null));

  useKeyDown('Escape', onClose, open);

  useEffect(() => {
    if (!open) return undefined;
    const opener = /** @type {HTMLElement | null} */ (document.activeElement);
    const first = /** @type {HTMLElement | null | undefined} */ (
      panelRef.current?.querySelector('input, select, textarea, button')
    );
    first?.focus();
    return () => opener?.focus?.();
  }, [open]);

  if (!open) return null;

  return (
    <div
      className="drawer-backdrop"
      role="presentation"
      onMouseDown={(event) => event.target === event.currentTarget && onClose()}
    >
      <aside
        className="drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        ref={panelRef}
      >
        <header className="drawer-header">
          <h2 id={titleId} className="drawer-title">
            {title}
          </h2>
          <button type="button" className="drawer-close" aria-label="Close" onClick={onClose}>
            ×
          </button>
        </header>
        <div className="drawer-body">{children}</div>
      </aside>
    </div>
  );
}

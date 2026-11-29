import './Spotlight.css';
import { useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';

/**
 * A search box floating over a blurred page. Closes on Escape or a click outside it, and gives
 * focus back to whatever opened it.
 */
export function Spotlight({ open, label, onClose, children }) {
  const panelRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const opener = document.activeElement;
    panelRef.current?.querySelector('input')?.focus();
    const onKeyDown = (event) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('keydown', onKeyDown);
      opener?.focus?.();
    };
  }, [open, onClose]);

  if (!open) return null;

  // Rendered on the body so a transformed or filtered parent (the dock) can't trap its fixed layout.
  return createPortal(
    // The backdrop click is a mouse shortcut only; Escape is the keyboard way to close.
    // eslint-disable-next-line jsx-a11y/no-static-element-interactions
    <div
      className="spotlight-backdrop"
      onMouseDown={(event) => event.target === event.currentTarget && onClose()}
    >
      <div className="spotlight" role="dialog" aria-modal="true" aria-label={label} ref={panelRef}>
        {children}
      </div>
    </div>,
    document.body,
  );
}

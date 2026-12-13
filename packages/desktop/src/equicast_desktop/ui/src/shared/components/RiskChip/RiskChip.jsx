import './RiskChip.css';
import { useEffect, useId, useRef, useState } from 'react';
import config from '../../../config/config.json';
import { RiskDetails } from '../RiskDetails/RiskDetails.jsx';

const { levels, lowUpTo, mediumUpTo } = config.risk;

/** @param {number | null} level @returns {'none' | 'low' | 'medium' | 'high'} */
function group(level) {
  if (level == null) return 'none';
  if (level <= lowUpTo) return 'low';
  return level <= mediumUpTo ? 'medium' : 'high';
}

/**
 * The risk level of one instrument as a chip that opens the figures behind it.
 *
 * @param {{ risk: import('../RiskDetails/RiskDetails.jsx').Risk,
 *   children?: import('react').ReactNode }} props `children` adds to the details.
 */
export function RiskChip({ risk, children }) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(/** @type {HTMLDivElement | null} */ (null));
  const buttonRef = useRef(/** @type {HTMLButtonElement | null} */ (null));
  const panelId = useId();

  useEffect(() => {
    if (!open) return undefined;
    /** @param {KeyboardEvent} event */
    const onKey = (event) => {
      if (event.key !== 'Escape') return;
      setOpen(false);
      buttonRef.current?.focus();
    };
    /** @param {Event} event */
    const onOutside = (event) => {
      if (!rootRef.current?.contains(/** @type {Node} */ (event.target))) setOpen(false);
    };
    document.addEventListener('keydown', onKey);
    document.addEventListener('pointerdown', onOutside);
    document.addEventListener('focusin', onOutside);
    return () => {
      document.removeEventListener('keydown', onKey);
      document.removeEventListener('pointerdown', onOutside);
      document.removeEventListener('focusin', onOutside);
    };
  }, [open]);

  return (
    <div className="risk" ref={rootRef} data-group={group(risk.level)}>
      <button
        type="button"
        ref={buttonRef}
        className="risk-chip"
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        onClick={() => setOpen(!open)}
      >
        <span>
          <span className="visually-hidden">Risk:</span> {risk.name}
          {risk.level != null && (
            <span className="visually-hidden">
              , level {risk.level} of {levels}
            </span>
          )}
        </span>
        {risk.level != null && (
          <span className="risk-scale" aria-hidden="true">
            {Array.from({ length: levels }, (_, index) => (
              <span key={index} data-current={index + 1 === risk.level || undefined}>
                {index + 1 === risk.level ? risk.level : ''}
              </span>
            ))}
          </span>
        )}
      </button>
      {open && (
        <RiskDetails id={panelId} risk={risk}>
          {children}
        </RiskDetails>
      )}
    </div>
  );
}

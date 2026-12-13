import { useRef, useState } from 'react';
import { InfoIcon } from '../../../icons/glyphs/glyphs.jsx';
import { useDismiss } from '../../../hooks/useDismiss.js';
import { useLicenseType } from '../../../hooks/useLicenseType.js';
import legal from '../../../content/legal.json';

const licenseNotes = new Map(Object.entries(legal.licenseNotes));

/** Info icon: data disclaimers, shown on hover, focus or click. */
export function InfoTool() {
  const [pinned, setPinned] = useState(false);
  const [hovered, setHovered] = useState(false);
  const ref = useRef(null);
  const license = useLicenseType();
  useDismiss(pinned, ref, () => setPinned(false));
  const open = pinned || hovered;

  return (
    <div
      className="dock-slot"
      ref={ref}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <button
        type="button"
        className="dock-button"
        aria-label="About equiCast data"
        aria-expanded={open}
        onClick={() => setPinned(!pinned)}
      >
        <InfoIcon />
      </button>
      {open && (
        <div className="dock-popover info-popover" role="tooltip">
          <p className="info-title">
            © {new Date().getFullYear()} equiCast · {legal.version}
          </p>
          <p className="disclaimer disclaimer-strong">{legal.disclaimers.strong}</p>
          <p className="disclaimer">{legal.disclaimers.data}</p>
          {license && <p className="disclaimer">{licenseNotes.get(license)}</p>}
        </div>
      )}
    </div>
  );
}

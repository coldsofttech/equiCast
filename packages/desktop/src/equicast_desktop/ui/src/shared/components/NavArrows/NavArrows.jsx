import { BsArrowLeft, BsArrowRight } from 'react-icons/bs';
import { useNavigate } from 'react-router-dom';
import { useHistoryArrows } from '../../../hooks/useHistoryArrows.js';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import { shortcut } from '../../../utils/shortcuts.js';

const backKeys = shortcut('back');
const nextKeys = shortcut('next');

/**
 * The dock's Back and Next arrows, also Alt+Left and Alt+Right. Each shows only when there is a
 * page to go to.
 */
export function NavArrows() {
  const navigate = useNavigate();
  const { canGoBack, canGoForward } = useHistoryArrows();
  const arrows = [
    { label: 'Go back', keys: backKeys, step: -1, usable: canGoBack, Arrow: BsArrowLeft },
    { label: 'Go forward', keys: nextKeys, step: 1, usable: canGoForward, Arrow: BsArrowRight },
  ];

  useKeyDown(
    (event) => arrows.some(({ keys }) => keys.matches(event)),
    (event) => {
      // Always, or the window's own Alt+arrows would leave the signed-in pages.
      event.preventDefault();
      const arrow = arrows.find(({ keys }) => keys.matches(event));
      if (arrow?.usable) navigate(arrow.step);
    },
  );

  if (!canGoBack && !canGoForward) return null;

  return (
    <>
      {arrows
        .filter(({ usable }) => usable)
        .map(({ label, keys, step, Arrow }) => (
          <button
            key={label}
            type="button"
            className="dock-button"
            aria-label={label}
            aria-keyshortcuts={keys.aria}
            title={`${label} (${keys.label})`}
            onClick={() => navigate(step)}
          >
            <Arrow aria-hidden="true" />
          </button>
        ))}
      <span className="dock-divider" aria-hidden="true" />
    </>
  );
}

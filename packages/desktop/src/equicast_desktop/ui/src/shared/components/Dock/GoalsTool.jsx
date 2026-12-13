import { useNavigate } from 'react-router-dom';
import { TargetIcon } from '../../../icons/glyphs/TargetIcon.jsx';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import config from '../../../config/config.json';
import { shortcut } from '../../../utils/shortcuts.js';

const { routes } = config.dock;
const keys = shortcut('goals');

/** Target icon: opens the goals, or Ctrl+Shift+G anywhere. */
export function GoalsTool() {
  const navigate = useNavigate();

  useKeyDown(keys.matches, (event) => {
    // Browsers use this to search backwards, so keep it from them.
    event.preventDefault();
    navigate(routes.goals);
  });

  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Goals"
      aria-keyshortcuts={keys.aria}
      title={`Goals (${keys.label})`}
      onClick={() => navigate(routes.goals)}
    >
      <TargetIcon />
    </button>
  );
}

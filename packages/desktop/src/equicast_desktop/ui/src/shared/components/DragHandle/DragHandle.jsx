import './DragHandle.css';
import { BsGripVertical } from 'react-icons/bs';

/**
 * The grip a row is moved by: dragged with the mouse, or focused and moved with the arrow keys.
 * @param {object} props
 * @param {string} props.name What it moves.
 * @param {(event: import('react').DragEvent<HTMLElement>) => void} props.onDragStart
 * @param {() => void} props.onDragEnd
 * @param {(step: number, handle: HTMLElement) => void} props.onStep
 */
export function DragHandle({ name, onDragStart, onDragEnd, onStep }) {
  return (
    <button
      type="button"
      className="drag-handle"
      draggable
      aria-label={`Move ${name}`}
      aria-keyshortcuts="ArrowUp ArrowDown"
      title="Drag, or use the up and down arrow keys"
      onDragStart={onDragStart}
      onDragEnd={onDragEnd}
      onKeyDown={(event) => {
        if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
        // Stops the page scrolling.
        event.preventDefault();
        onStep(event.key === 'ArrowUp' ? -1 : 1, event.currentTarget);
      }}
    >
      <BsGripVertical aria-hidden="true" />
    </button>
  );
}

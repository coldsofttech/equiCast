import './IconPicker.css';
import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { Icon } from './icons.jsx';

/**
 * A dropdown that shows each icon next to its name. `icons` is one of the sets from `icons.jsx`;
 * `value` is a stored icon key, or ''.
 */
export function IconPicker({ icons, value, onChange, labelledBy }) {
  const OPTIONS = useMemo(
    () => [['', 'No icon'], ...icons.map(({ key, label }) => [key, label])],
    [icons],
  );
  const listId = useId();
  const rootRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const selected = Math.max(
    0,
    OPTIONS.findIndex(([key]) => key === value),
  );

  useEffect(() => {
    if (!open) return undefined;
    const onMouseDown = (event) => {
      if (!rootRef.current?.contains(event.target)) setOpen(false);
    };
    document.addEventListener('mousedown', onMouseDown);
    return () => document.removeEventListener('mousedown', onMouseDown);
  }, [open]);

  useEffect(() => {
    if (open) document.getElementById(`${listId}-${active}`)?.scrollIntoView?.({ block: 'nearest' });
  }, [open, active, listId]);

  function openList() {
    setActive(selected);
    setOpen(true);
  }

  function choose(index) {
    onChange(OPTIONS[index][0]);
    setOpen(false);
  }

  function onKeyDown(event) {
    const last = OPTIONS.length - 1;
    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault();
        if (!open) openList();
        else setActive((index) => Math.min(index + 1, last));
        break;
      case 'ArrowUp':
        event.preventDefault();
        if (!open) openList();
        else setActive((index) => Math.max(index - 1, 0));
        break;
      case 'Home':
        if (open) {
          event.preventDefault();
          setActive(0);
        }
        break;
      case 'End':
        if (open) {
          event.preventDefault();
          setActive(last);
        }
        break;
      case 'Enter':
      case ' ':
        if (open) {
          event.preventDefault();
          choose(active);
        }
        break;
      case 'Escape':
        if (open) {
          // Close only the list, not a drawer around it.
          event.stopPropagation();
          setOpen(false);
        }
        break;
      default:
    }
  }

  return (
    <div className="icon-picker" ref={rootRef}>
      <button
        type="button"
        role="combobox"
        className="login-field icon-picker-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-labelledby={labelledBy}
        aria-activedescendant={open ? `${listId}-${active}` : undefined}
        onClick={() => (open ? setOpen(false) : openList())}
        onKeyDown={onKeyDown}
      >
        <Icon name={value} />
        <span className="icon-picker-text">{OPTIONS[selected][1]}</span>
        <span className="icon-picker-caret" aria-hidden="true">
          ▾
        </span>
      </button>
      {open && (
        <ul className="icon-picker-list" id={listId} role="listbox" aria-labelledby={labelledBy}>
          {OPTIONS.map(([key, label], index) => (
            // Keyboard use goes through the combobox button, which keeps focus.
            // eslint-disable-next-line jsx-a11y/click-events-have-key-events
            <li
              key={key || 'none'}
              id={`${listId}-${index}`}
              role="option"
              aria-selected={key === value}
              className={`icon-picker-option${index === active ? ' is-active' : ''}`}
              onMouseEnter={() => setActive(index)}
              onClick={() => choose(index)}
            >
              <span className="icon-picker-glyph">
                <Icon name={key} />
              </span>
              {label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

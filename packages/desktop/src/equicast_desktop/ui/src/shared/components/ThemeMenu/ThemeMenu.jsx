import { useEffect, useRef, useState } from 'react';
import './ThemeMenu.css';
import { useDismiss } from '../../../hooks/useDismiss.js';
import { MonitorIcon, MoonIcon, SunIcon } from '../../../icons/glyphs/glyphs.jsx';

const OPTIONS = [
  { value: 'dark', label: 'Dark', Icon: MoonIcon },
  { value: 'light', label: 'Light', Icon: SunIcon },
  { value: 'system', label: 'System', Icon: MonitorIcon },
];

const STEPS = { ArrowDown: 1, ArrowUp: -1 };

/**
 * A button showing the current theme, with a menu to choose another.
 * @param {{
 *   theme: string,
 *   onChange: (theme: string) => void,
 *   className: string,
 *   opens?: 'up' | 'down',
 * }} props `className` styles the button; `opens` is the side the menu appears on.
 */
export function ThemeMenu({ theme, onChange, className, opens = 'down' }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const button = useRef(null);
  const menu = useRef(null);
  useDismiss(open, ref, () => setOpen(false));

  useEffect(() => {
    if (open) menu.current?.querySelector('[aria-checked="true"]')?.focus();
  }, [open]);

  const current = OPTIONS.find((option) => option.value === theme) ?? OPTIONS[0];

  function close() {
    setOpen(false);
    button.current?.focus();
  }

  /** @param {import('react').KeyboardEvent} event */
  function onKeyDown(event) {
    if (event.key === 'Escape') close();
    const step = STEPS[event.key];
    if (!step) return;
    event.preventDefault();
    const items = [...menu.current.querySelectorAll('[role="menuitemradio"]')];
    const next = items.indexOf(document.activeElement) + step;
    items[(next + items.length) % items.length].focus();
  }

  return (
    <div className="theme-menu" ref={ref}>
      <button
        ref={button}
        type="button"
        className={className}
        aria-label={`Theme: ${current.label}`}
        title={`Theme: ${current.label}`}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <current.Icon />
      </button>
      {open && (
        <div
          ref={menu}
          className={`theme-menu__list theme-menu__list--${opens}`}
          role="menu"
          aria-label="Theme"
          tabIndex={-1}
          onKeyDown={onKeyDown}
        >
          {OPTIONS.map(({ value, label, Icon }) => (
            <button
              key={value}
              type="button"
              role="menuitemradio"
              aria-checked={value === current.value}
              className="theme-menu__item"
              onClick={() => {
                onChange(value);
                close();
              }}
            >
              <Icon />
              {label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

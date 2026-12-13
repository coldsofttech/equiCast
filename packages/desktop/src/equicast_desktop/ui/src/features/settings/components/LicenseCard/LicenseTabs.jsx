import { useRef } from 'react';

const STEPS = new Map([
  ['ArrowLeft', -1],
  ['ArrowRight', 1],
]);

/**
 * The tab bar of the license card. The arrow keys move between tabs.
 * @param {object} props
 * @param {{id: string, label: string}[]} props.tabs
 * @param {string} props.selected
 * @param {(id: string) => void} props.onSelect
 */
export function LicenseTabs({ tabs, selected, onSelect }) {
  const list = useRef(null);

  function move(event) {
    const step = STEPS.get(event.key);
    if (!step) return;
    event.preventDefault();
    const at = tabs.findIndex((tab) => tab.id === selected);
    const next = (at + step + tabs.length) % tabs.length;
    onSelect(tabs.at(next).id);
    list.current.children.item(next).focus();
  }

  return (
    <div ref={list} className="login-tabs license-tabs" role="tablist" aria-label="License">
      {tabs.map(({ id, label }) => (
        <button
          key={id}
          type="button"
          role="tab"
          id={`license-tab-${id}`}
          aria-selected={selected === id}
          aria-controls="license-tabpanel"
          tabIndex={selected === id ? 0 : -1}
          onClick={() => onSelect(id)}
          onKeyDown={move}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

/**
 * Accordion section: a heading button that shows or hides its body.
 *
 * @param {{ id: string, title: string, count: number, open: boolean, onToggle: () => void,
 *   children: import('react').ReactNode }} props
 */
export function ImportAccordion({ id, title, count, open, onToggle, children }) {
  return (
    <section className="profile-card import-accordion">
      <h2 className="import-accordion-title">
        <button
          type="button"
          className="import-accordion-button"
          aria-expanded={open}
          aria-controls={`${id}-panel`}
          id={`${id}-button`}
          onClick={onToggle}
        >
          <span>
            {title} <span className="chip">{count}</span>
          </span>
          <span aria-hidden="true">{open ? '▾' : '▸'}</span>
        </button>
      </h2>
      {open && (
        <div
          className="import-accordion-panel"
          id={`${id}-panel`}
          role="region"
          aria-labelledby={`${id}-button`}
        >
          {children}
        </div>
      )}
    </section>
  );
}

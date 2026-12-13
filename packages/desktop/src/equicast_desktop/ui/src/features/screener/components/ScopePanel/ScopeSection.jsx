import { BsChevronDown } from 'react-icons/bs';

/**
 * One collapsible group of settings in the scope panel.
 * @param {{ title: string, hint?: string, open?: boolean, children: import('react').ReactNode }} props
 */
export function ScopeSection({ title, hint = '', open = false, children }) {
  return (
    <details className="scope-section" open={open}>
      <summary>
        <span className="scope-section-title">{title}</span>
        {hint && <span className="scope-section-hint muted">{hint}</span>}
        <BsChevronDown className="scope-section-chevron" aria-hidden="true" />
      </summary>
      <div className="scope-section-body">{children}</div>
    </details>
  );
}

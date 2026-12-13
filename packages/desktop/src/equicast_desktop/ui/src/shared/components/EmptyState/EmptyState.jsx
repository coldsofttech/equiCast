import './EmptyState.css';

/**
 * @param {object} props
 * @param {string} props.title
 * @param {string} [props.description]
 * @param {string} [props.action] Label of the action button; the button is hidden when omitted.
 * @param {() => void} [props.onAction]
 */
export function EmptyState({ title, description, action, onAction }) {
  return (
    <div className="empty-state">
      <h3>{title}</h3>
      <p>{description}</p>
      {action && (
        <button type="button" className="button-primary" onClick={onAction}>
          {action}
        </button>
      )}
    </div>
  );
}

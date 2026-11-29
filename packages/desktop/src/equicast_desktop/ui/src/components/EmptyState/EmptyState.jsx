import './EmptyState.css';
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

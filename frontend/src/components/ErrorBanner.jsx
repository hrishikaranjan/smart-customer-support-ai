export default function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="error-banner" role="alert">
      <span>{message}</span>
      {onRetry && <button className="btn btn-outline btn-small" onClick={onRetry}>Retry</button>}
    </div>
  );
}

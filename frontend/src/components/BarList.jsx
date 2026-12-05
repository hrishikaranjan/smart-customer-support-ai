/** Horizontal bars for distributions (priority / status / sentiment). Data comes from the API. */
export default function BarList({ items, colors = {} }) {
  const max = Math.max(1, ...items.map((item) => item.count));
  return (
    <ul className="bar-list">
      {items.map((item) => (
        <li key={item.label}>
          <span className="bar-label">{item.label}</span>
          <span className="bar-track">
            <span className="bar-fill" style={{ width: `${(item.count / max) * 100}%`, background: colors[item.label] || "var(--teal)" }} />
          </span>
          <span className="bar-count mono">{item.count}</span>
        </li>
      ))}
    </ul>
  );
}

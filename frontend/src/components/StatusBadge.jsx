const STATUS_CLASS = {
  Open: "status-open",
  "In Progress": "status-inprogress",
  Pending: "status-pending",
  Resolved: "status-resolved",
};

export default function StatusBadge({ status }) {
  return (
    <span className={`badge ${STATUS_CLASS[status] || "status-open"}`}>
      <span className="badge-dot" />
      {status}
    </span>
  );
}

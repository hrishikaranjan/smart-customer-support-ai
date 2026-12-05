import StatusBadge from "./StatusBadge.jsx";
import SentimentBadge from "./SentimentBadge.jsx";
import PriorityBadge from "./PriorityBadge.jsx";
import { formatShortDateTime } from "../utils/date.js";

function shorten(text, length) {
  if (!text) return "";
  return text.length > length ? `${text.slice(0, length)}…` : text;
}

export default function TicketTable({ tickets, onSelect }) {
  return (
    <div className="data-table-wrap table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Ticket</th><th>Customer</th><th>Subject</th><th>Sentiment</th>
            <th>Priority</th><th>Status</th><th>Created</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr key={ticket.ticket_id} tabIndex={0} onClick={() => onSelect(ticket)}
                onKeyDown={(event) => event.key === "Enter" && onSelect(ticket)}>
              <td className="mono">{ticket.ticket_id}</td>
              <td>{ticket.customer_name || <span className="muted">Chat customer</span>}</td>
              <td>{shorten(ticket.subject || ticket.issue, 48)}</td>
              <td><SentimentBadge sentiment={ticket.sentiment} /></td>
              <td><PriorityBadge priority={ticket.priority} /></td>
              <td><StatusBadge status={ticket.status} /></td>
              <td className="mono">{formatShortDateTime(ticket.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

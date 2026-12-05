import { useCallback, useEffect, useState } from "react";
import StatusBadge from "./StatusBadge.jsx";
import SentimentBadge from "./SentimentBadge.jsx";
import LoadingSpinner from "./LoadingSpinner.jsx";
import ErrorBanner from "./ErrorBanner.jsx";
import { api } from "../services/api.js";
import { formatDateTime } from "../utils/date.js";

const STATUSES = ["Open", "In Progress", "Pending", "Resolved"];
const PRIORITIES = ["Low", "Medium", "High"];

/** Staff drawer: full ticket, editable status/priority, notes and the change history. */
export default function TicketDetails({ ticketId, onClose, onChanged }) {
  const [ticket, setTicket] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [note, setNote] = useState("");
  const [noteInternal, setNoteInternal] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setTicket(await api.getTicket(ticketId));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [ticketId]);

  useEffect(() => {
    load();
  }, [load]);

  async function applyChange(changes) {
    setSaving(true);
    setError("");
    try {
      const updated = await api.updateTicket(ticketId, changes);
      setTicket(updated);
      onChanged?.(updated);
    } catch (err) {
      setError(err.message); // the select keeps showing the saved value because state was not changed
    } finally {
      setSaving(false);
    }
  }

  async function addNote(event) {
    event.preventDefault();
    if (!note.trim()) return;
    setSaving(true);
    setError("");
    try {
      await api.addTicketNote(ticketId, note.trim(), noteInternal);
      setNote("");
      setTicket(await api.getTicket(ticketId));
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <div className="drawer-panel" onClick={(event) => event.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h3 className="mono">{ticketId}</h3>
            {ticket && <StatusBadge status={ticket.status} />}
          </div>
          <button className="drawer-close" onClick={onClose} aria-label="Close">✕</button>
        </div>

        <ErrorBanner message={error} onRetry={ticket ? undefined : load} />
        {loading && <LoadingSpinner label="Loading ticket..." />}

        {ticket && (
          <>
            <div className="drawer-section">
              <div className="label">Subject</div>
              <div className="value">{ticket.subject || ticket.issue}</div>
            </div>
            <div className="drawer-section">
              <div className="label">Description</div>
              <div className="value">{ticket.issue}</div>
            </div>

            <div className="drawer-section drawer-two">
              <label>
                <div className="label">Status</div>
                <select className="status-select" value={ticket.status} disabled={saving}
                        onChange={(event) => applyChange({ status: event.target.value })}>
                  {STATUSES.map((value) => <option key={value}>{value}</option>)}
                </select>
              </label>
              <label>
                <div className="label">Priority</div>
                <select className="status-select" value={ticket.priority} disabled={saving}
                        onChange={(event) => applyChange({ priority: event.target.value })}>
                  {PRIORITIES.map((value) => <option key={value}>{value}</option>)}
                </select>
              </label>
            </div>

            <div className="drawer-section">
              <div className="label">Customer</div>
              <div className="value">
                {ticket.customer_name || "Chat customer (no name given)"}
                {ticket.customer_email && <div className="muted">{ticket.customer_email}</div>}
                {ticket.order_id && <div className="muted mono">Order {ticket.order_id}</div>}
                <div className="muted mono">Session {ticket.session_id}</div>
              </div>
            </div>

            <div className="drawer-section">
              <div className="label">Customer mood</div>
              <SentimentBadge sentiment={ticket.sentiment} />
            </div>

            {ticket.summary && (
              <div className="drawer-section">
                <div className="label">AI conversation summary</div>
                <div className="value">{ticket.summary}</div>
              </div>
            )}

            <div className="drawer-section">
              <div className="label">Add a note</div>
              <form onSubmit={addNote} className="note-form">
                <textarea rows={3} value={note} onChange={(event) => setNote(event.target.value)}
                          placeholder="Write an update..." maxLength={2000} />
                <label className="checkbox">
                  <input type="checkbox" checked={!noteInternal} onChange={(event) => setNoteInternal(!event.target.checked)} />
                  Visible to the customer when they track this ticket
                </label>
                <button className="btn btn-primary btn-small" disabled={saving || !note.trim()}>Add note</button>
              </form>
            </div>

            <div className="drawer-section">
              <div className="label">History</div>
              <ul className="timeline">
                {[...ticket.events].reverse().map((event) => (
                  <li key={event.id}>
                    <div className="timeline-detail">
                      {event.detail}
                      {event.event_type === "note" && (
                        <span className={`note-tag ${event.internal ? "internal" : "public"}`}>
                          {event.internal ? "internal" : "customer-visible"}
                        </span>
                      )}
                    </div>
                    <div className="timeline-meta">{event.actor} · {formatDateTime(event.created_at)}</div>
                  </li>
                ))}
              </ul>
            </div>

            <div className="drawer-section">
              <div className="label">Created</div>
              <div className="value mono">{formatDateTime(ticket.created_at)}</div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

import { useState } from "react";
import Header from "../components/Header.jsx";
import TicketForm from "../components/TicketForm.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { api } from "../services/api.js";
import { getCurrentSessionId, listMyTickets, rememberTicket } from "../services/sessions.js";
import { formatDateTime } from "../utils/date.js";

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export default function SupportPage({ onMenuClick }) {
  const sessionId = getCurrentSessionId();
  const [created, setCreated] = useState(null);
  const [myTickets, setMyTickets] = useState(() => listMyTickets());
  const [trackId, setTrackId] = useState("");
  const [trackEmail, setTrackEmail] = useState("");
  const [tracked, setTracked] = useState(null);
  const [trackError, setTrackError] = useState("");
  const [tracking, setTracking] = useState(false);

  async function createTicket(payload) {
    const result = await api.createPublicTicket({ ...payload, session_id: sessionId });
    rememberTicket({ ticket_id: result.ticket_id, email: payload.customer_email, subject: payload.subject });
    setMyTickets(listMyTickets());
    setCreated(result);
  }

  async function track(ticketId, email) {
    setTrackError("");
    setTracked(null);
    if (ticketId.trim().length < 5) return setTrackError("Enter your ticket ID, for example TKT-10001.");
    if (email.trim() && !EMAIL.test(email.trim())) return setTrackError("Enter a valid email address.");
    setTracking(true);
    try {
      // The current chat session is sent too, so tickets created by Ava in this browser need no email.
      setTracked(await api.trackTicket({
        ticket_id: ticketId.trim().toUpperCase(), email: email.trim() || undefined, session_id: sessionId,
      }));
    } catch (error) {
      setTrackError(error.message);
    } finally {
      setTracking(false);
    }
  }

  return (
    <div className="page-shell">
      <Header title="My Tickets" subtitle="Create a support ticket or track an existing one" onMenuClick={onMenuClick} />
      <div className="page-scroll">
        <div className="page-inner two-col">
          <section className="panel">
            <h2>Create a ticket</h2>
            <p className="muted">Prefer a human? Describe the problem and our team will follow up.</p>
            {created ? (
              <div className="notice notice-ok">
                <strong>{created.message}</strong>
                <div className="big-id mono">{created.ticket_id}</div>
                <button className="btn btn-outline btn-small" onClick={() => setCreated(null)}>Create another</button>
              </div>
            ) : (
              <TicketForm submitLabel="Submit ticket" onSubmit={createTicket} />
            )}
          </section>

          <section className="panel">
            <h2>Track a ticket</h2>
            <form className="form-grid" onSubmit={(event) => { event.preventDefault(); track(trackId, trackEmail); }}>
              <label className="form-field"><span>Ticket ID</span>
                <input value={trackId} onChange={(event) => setTrackId(event.target.value)} placeholder="TKT-10001" maxLength={20} />
              </label>
              <label className="form-field"><span>Email used on the ticket</span>
                <input type="email" value={trackEmail} onChange={(event) => setTrackEmail(event.target.value)} maxLength={120} />
              </label>
              <div className="form-actions">
                <button className="btn btn-primary" disabled={tracking}>{tracking ? "Checking..." : "Track ticket"}</button>
              </div>
            </form>
            <p className="muted small">Tickets created by Ava in this browser can be tracked without an email.</p>
            <ErrorBanner message={trackError} />

            {tracked && (
              <div className="track-result">
                <div className="track-head">
                  <span className="mono">{tracked.ticket_id}</span><StatusBadge status={tracked.status} />
                </div>
                <div>{tracked.subject}</div>
                <ul className="timeline">
                  {[...tracked.events].reverse().map((event, index) => (
                    <li key={index}>
                      <div className="timeline-detail">{event.detail}</div>
                      <div className="timeline-meta">{formatDateTime(event.created_at)}</div>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {myTickets.length > 0 && (
              <>
                <h3>Tickets created in this browser</h3>
                <ul className="simple-list">
                  {myTickets.map((ticket) => (
                    <li key={ticket.ticket_id}>
                      <span><span className="mono">{ticket.ticket_id}</span> · {ticket.subject}</span>
                      <button className="btn btn-outline btn-small"
                              onClick={() => { setTrackId(ticket.ticket_id); setTrackEmail(ticket.email); track(ticket.ticket_id, ticket.email); }}>
                        Track
                      </button>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

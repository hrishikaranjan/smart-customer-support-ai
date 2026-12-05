import { useCallback, useEffect, useState } from "react";
import Header from "../components/Header.jsx";
import DashboardCard from "../components/DashboardCard.jsx";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import TicketTable from "../components/TicketTable.jsx";
import TicketDetails from "../components/TicketDetails.jsx";
import BarList from "../components/BarList.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import SentimentBadge from "../components/SentimentBadge.jsx";
import { api } from "../services/api.js";
import { formatShortDateTime } from "../utils/date.js";

const PRIORITY_COLORS = { Low: "var(--text-muted)", Medium: "var(--amber)", High: "var(--red)" };
const STATUS_COLORS = { Open: "var(--amber)", "In Progress": "var(--teal)", Pending: "var(--slate)", Resolved: "var(--green)" };
const SENTIMENT_COLORS = { positive: "var(--green)", neutral: "var(--text-muted)", frustrated: "var(--amber)", angry: "var(--red)" };
const REFRESH_MS = 20000;

export default function DashboardPage({ onMenuClick }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatedAt, setUpdatedAt] = useState(null);
  const [selectedId, setSelectedId] = useState(null);

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      setData(await api.getDashboard());
      setUpdatedAt(new Date());
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  // Numbers come from the database on every call; refresh automatically so changes show up.
  useEffect(() => {
    load();
    const timer = setInterval(() => load(true), REFRESH_MS);
    return () => clearInterval(timer);
  }, [load]);

  return (
    <div className="page-shell">
      <Header title="Dashboard" subtitle="Live overview from the support database" onMenuClick={onMenuClick}
              actions={<>
                {updatedAt && <span className="muted small">Updated {updatedAt.toLocaleTimeString()}</span>}
                <button className="btn btn-outline btn-small" onClick={() => load()}>Refresh</button>
              </>} />
      <div className="page-scroll">
        <div className="page-inner">
          <ErrorBanner message={error} onRetry={() => load()} />
          {loading && !data && <LoadingSpinner label="Loading dashboard..." />}

          {data && (
            <>
              <div className="stat-grid">
                <DashboardCard label="Total tickets" value={data.total_tickets} />
                <DashboardCard label="Open" value={data.open_tickets} />
                <DashboardCard label="In progress" value={data.in_progress_tickets} />
                <DashboardCard label="Pending" value={data.pending_tickets} hint="waiting on customer" />
                <DashboardCard label="Resolved" value={data.resolved_tickets} />
                <DashboardCard label="Conversations" value={data.total_conversations}
                               hint={`${data.active_conversations} active in the last hour`} />
                <DashboardCard label="Frustrated customers" value={data.frustrated_customers} hint="frustrated or angry" />
                <DashboardCard label="Avg AI response"
                               value={data.avg_response_ms == null ? "—" : `${(data.avg_response_ms / 1000).toFixed(1)}s`} />
              </div>

              <div className="chart-grid">
                <section className="panel"><h3>Ticket priority</h3>
                  <BarList items={data.priority_distribution} colors={PRIORITY_COLORS} /></section>
                <section className="panel"><h3>Ticket status</h3>
                  <BarList items={data.status_distribution} colors={STATUS_COLORS} /></section>
                <section className="panel"><h3>Customer sentiment</h3>
                  <BarList items={data.sentiment_distribution} colors={SENTIMENT_COLORS} /></section>
              </div>

              <div className="page-heading"><div><h2>Recent tickets</h2><p>Click a ticket to review or update it.</p></div></div>
              {data.recent_tickets.length === 0 ? (
                <EmptyState title="No tickets yet" description="Tickets created by Ava, customers or staff appear here." />
              ) : (
                <TicketTable tickets={data.recent_tickets} onSelect={(ticket) => setSelectedId(ticket.ticket_id)} />
              )}

              <div className="page-heading"><div><h2>Recent customer activity</h2></div></div>
              {data.recent_activity.length === 0 ? (
                <EmptyState title="No conversations yet" description="Customer chats will show up here." />
              ) : (
                <ul className="activity-list">
                  {data.recent_activity.map((item) => (
                    <li key={item.session_id}>
                      <div>
                        <div>{item.preview || "(no message)"}</div>
                        <div className="muted small mono">{item.session_id} · {item.message_count} messages</div>
                      </div>
                      <div className="activity-right">
                        <SentimentBadge sentiment={item.last_sentiment} />
                        <span className="muted small">{formatShortDateTime(item.last_message_at)}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </div>
      </div>

      {selectedId && (
        <TicketDetails ticketId={selectedId} onClose={() => setSelectedId(null)} onChanged={() => load(true)} />
      )}
    </div>
  );
}

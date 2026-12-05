import { useCallback, useEffect, useState } from "react";
import Header from "../components/Header.jsx";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import TicketTable from "../components/TicketTable.jsx";
import TicketDetails from "../components/TicketDetails.jsx";
import TicketForm from "../components/TicketForm.jsx";
import Modal from "../components/Modal.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import { api } from "../services/api.js";

const STATUSES = ["Open", "In Progress", "Pending", "Resolved"];
const PRIORITIES = ["Low", "Medium", "High"];

export default function TicketsPage({ onMenuClick }) {
  const [tickets, setTickets] = useState([]);
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [creating, setCreating] = useState(false);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search.trim()), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setTickets(await api.listTickets({ status, priority, q: debouncedSearch }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [status, priority, debouncedSearch]);

  useEffect(() => {
    load();
  }, [load]);

  async function createTicket(payload) {
    const created = await api.createTicket(payload);
    setCreating(false);
    setSelectedId(created.ticket_id);
    load();
  }

  async function exportCsv() {
    setExporting(true);
    setError("");
    try {
      const blob = await api.exportTicketsCsv({ status, priority, q: debouncedSearch });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "tickets.csv";
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    } finally {
      setExporting(false);
    }
  }

  const hasFilters = status || priority || debouncedSearch;

  return (
    <div className="page-shell">
      <Header title="Ticket Queue" subtitle="Search, filter and manage support tickets" onMenuClick={onMenuClick}
              actions={<>
                <button className="btn btn-outline btn-small" onClick={exportCsv} disabled={exporting}>
                  {exporting ? "Exporting..." : "Export CSV"}
                </button>
                <button className="btn btn-primary btn-small" onClick={() => setCreating(true)}>New ticket</button>
              </>} />
      <div className="page-scroll">
        <div className="page-inner">
          <div className="toolbar">
            <input className="search-input" placeholder="Search by ticket, customer, email, order or subject..."
                   value={search} onChange={(event) => setSearch(event.target.value)} aria-label="Search tickets" />
            <select value={status} onChange={(event) => setStatus(event.target.value)} aria-label="Filter by status">
              <option value="">All statuses</option>
              {STATUSES.map((value) => <option key={value}>{value}</option>)}
            </select>
            <select value={priority} onChange={(event) => setPriority(event.target.value)} aria-label="Filter by priority">
              <option value="">All priorities</option>
              {PRIORITIES.map((value) => <option key={value}>{value}</option>)}
            </select>
            {hasFilters && (
              <button className="btn btn-outline btn-small" onClick={() => { setStatus(""); setPriority(""); setSearch(""); }}>
                Clear filters
              </button>
            )}
          </div>

          <ErrorBanner message={error} onRetry={load} />
          {loading ? (
            <LoadingSpinner label="Loading tickets..." />
          ) : tickets.length === 0 ? (
            <EmptyState title={hasFilters ? "No tickets match your filters" : "No tickets yet"}
                        description={hasFilters ? "Try different filters or clear the search."
                                                : "Create a ticket, or wait for a customer to be escalated."} />
          ) : (
            <>
              <p className="muted small">{tickets.length} ticket{tickets.length === 1 ? "" : "s"}</p>
              <TicketTable tickets={tickets} onSelect={(ticket) => setSelectedId(ticket.ticket_id)} />
            </>
          )}
        </div>
      </div>

      {creating && (
        <Modal title="New ticket" onClose={() => setCreating(false)}>
          <TicketForm showPriority submitLabel="Create ticket" onSubmit={createTicket} onCancel={() => setCreating(false)} />
        </Modal>
      )}
      {selectedId && <TicketDetails ticketId={selectedId} onClose={() => setSelectedId(null)} onChanged={load} />}
    </div>
  );
}

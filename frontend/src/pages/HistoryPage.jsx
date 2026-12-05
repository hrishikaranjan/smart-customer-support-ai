import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import SentimentBadge from "../components/SentimentBadge.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { api } from "../services/api.js";
import { listSessionIds, setCurrentSessionId } from "../services/sessions.js";
import { formatDateTime, formatShortDateTime, formatTime } from "../utils/date.js";

/**
 * Staff see every conversation. Customers see only the conversations started in this
 * browser (their session ids are kept in localStorage) and can continue them.
 */
export default function HistoryPage({ onMenuClick }) {
  const { isStaff } = useAuth();
  const navigate = useNavigate();
  const [conversations, setConversations] = useState([]);
  const [selected, setSelected] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingThread, setLoadingThread] = useState(false);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setConversations(isStaff ? await api.listConversations() : await api.listMyConversations(listSessionIds()));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [isStaff]);

  useEffect(() => {
    load();
  }, [load]);

  async function openConversation(sessionId) {
    setSelected(sessionId);
    setLoadingThread(true);
    setError("");
    try {
      setMessages(isStaff ? await api.getConversation(sessionId) : await api.getChatHistory(sessionId));
    } catch (err) {
      setError(err.message);
      setMessages([]);
    } finally {
      setLoadingThread(false);
    }
  }

  function continueConversation(sessionId) {
    setCurrentSessionId(sessionId);
    navigate("/");
  }

  const visible = useMemo(() => {
    const text = filter.trim().toLowerCase();
    if (!text) return conversations;
    return conversations.filter((c) => c.preview.toLowerCase().includes(text) || c.session_id.toLowerCase().includes(text));
  }, [conversations, filter]);

  const mine = new Set(listSessionIds());

  return (
    <div className="page-shell">
      <Header title="Conversations" onMenuClick={onMenuClick}
              subtitle={isStaff ? "All customer conversations" : "Conversations started in this browser"} />
      <div className="page-scroll">
        <div className="page-inner">
          <ErrorBanner message={error} onRetry={load} />
          {loading ? (
            <LoadingSpinner label="Loading conversations..." />
          ) : conversations.length === 0 ? (
            <EmptyState title="No conversations yet"
                        description="Start chatting with Ava on the Support Chat page and your conversations will appear here." />
          ) : (
            <div className={`history-layout ${selected ? "with-thread" : ""}`}>
              <div>
                <input className="search-input" placeholder="Search conversations..." value={filter}
                       onChange={(event) => setFilter(event.target.value)} aria-label="Search conversations" />
                <div className="conv-list">
                  {visible.length === 0 && <div className="muted">No conversations match your search.</div>}
                  {visible.map((c) => (
                    <div key={c.session_id} tabIndex={0} role="button"
                         className={`conv-row ${selected === c.session_id ? "selected" : ""}`}
                         onClick={() => openConversation(c.session_id)}
                         onKeyDown={(event) => event.key === "Enter" && openConversation(c.session_id)}>
                      <div className="conv-row-left">
                        <div className="conv-row-id">{c.preview || c.session_id}</div>
                        <div className="conv-row-meta">
                          {c.message_count} messages · {formatShortDateTime(c.last_message_at)}
                        </div>
                      </div>
                      {isStaff && <SentimentBadge sentiment={c.last_sentiment} />}
                    </div>
                  ))}
                </div>
              </div>

              {selected && (
                <div className="panel thread-panel">
                  <div className="thread-head">
                    <span className="mono">{selected}</span>
                    {mine.has(selected) && (
                      <button className="btn btn-primary btn-small" onClick={() => continueConversation(selected)}>
                        Continue conversation
                      </button>
                    )}
                  </div>
                  {loadingThread ? (
                    <LoadingSpinner label="Loading messages..." />
                  ) : (
                    <div className="thread-messages">
                      {messages.map((m, index) => (
                        <div key={index} className={`thread-msg ${m.role}`}>
                          <div className="conv-row-meta">
                            <strong>{m.role === "user" ? "Customer" : "Ava"}</strong> · {formatDateTime(m.created_at)}
                            {isStaff && m.sentiment && <> · <SentimentBadge sentiment={m.sentiment} /></>}
                          </div>
                          <div>{m.content}</div>
                        </div>
                      ))}
                      {messages.length === 0 && <div className="muted">No messages in this conversation.</div>}
                      <div className="muted small">Last activity {messages.length ? formatTime(messages[messages.length - 1].created_at) : "-"}</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

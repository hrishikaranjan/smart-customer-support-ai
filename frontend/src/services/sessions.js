/**
 * Customer-side browser storage:
 *  - the current chat session id (conversation memory lives on the server under this id)
 *  - the list of this browser's session ids, so customers can see "My conversations"
 *  - tickets created from this browser, so they can be tracked again later
 * Session ids match the backend pattern ^[A-Za-z0-9_-]{8,64}$.
 */
const CURRENT_KEY = "smartsupport_session_id";
const LIST_KEY = "smartsupport_sessions";
const TICKETS_KEY = "smartsupport_my_tickets";
const MAX_SESSIONS = 20;

function readList(key) {
  try {
    const value = JSON.parse(localStorage.getItem(key) || "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

function createSessionId() {
  return `session_${Math.random().toString(36).slice(2, 10)}${Date.now().toString(36)}`;
}

export function listSessionIds() {
  return readList(LIST_KEY);
}

function remember(id) {
  const next = [id, ...listSessionIds().filter((existing) => existing !== id)].slice(0, MAX_SESSIONS);
  localStorage.setItem(LIST_KEY, JSON.stringify(next));
}

export function getCurrentSessionId() {
  let id = localStorage.getItem(CURRENT_KEY);
  if (!id) {
    id = createSessionId();
    localStorage.setItem(CURRENT_KEY, id);
  }
  remember(id);
  return id;
}

export function setCurrentSessionId(id) {
  localStorage.setItem(CURRENT_KEY, id);
  remember(id);
}

export function startNewSession() {
  const id = createSessionId();
  setCurrentSessionId(id);
  return id;
}

export function listMyTickets() {
  return readList(TICKETS_KEY);
}

export function rememberTicket({ ticket_id, email, subject }) {
  const rest = listMyTickets().filter((t) => t.ticket_id !== ticket_id);
  localStorage.setItem(TICKETS_KEY, JSON.stringify([{ ticket_id, email, subject }, ...rest].slice(0, 20)));
}

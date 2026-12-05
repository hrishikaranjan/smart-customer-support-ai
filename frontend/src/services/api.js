/**
 * api.js - the only file that talks to the FastAPI backend.
 *
 * - Base URL comes from VITE_API_URL (baked in at build time). In production a missing
 *   value is reported clearly instead of silently calling localhost.
 * - Every request has a timeout and turns failures into friendly ApiError messages.
 * - A 401 for a logged-in staff member (expired token) triggers the registered handler,
 *   which logs them out and sends them to the login page.
 */
import { getToken } from "./auth.js";

const configured = import.meta.env.VITE_API_URL || "";
const BASE_URL = (configured || (import.meta.env.DEV ? "http://localhost:8000" : "")).replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(message, status = 0, code = "http") {
    super(message);
    this.status = status;
    this.code = code; // "http" | "network" | "timeout" | "config"
  }
}

let unauthorizedHandler = null;
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

/** FastAPI sends detail as a string, or as a list of {loc, msg} for validation errors. */
function readableDetail(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const field = (item.loc || []).filter((part) => part !== "body").join(" ");
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join("; ");
  }
  return null;
}

function defaultMessage(status) {
  if (status === 401) return "Please log in to continue.";
  if (status === 403) return "You do not have permission to do this.";
  if (status === 404) return "The requested item was not found.";
  if (status === 429) return "Too many requests. Please wait a moment and try again.";
  if (status >= 500) return "The server had a problem. Please try again.";
  return `Request failed (${status}).`;
}

async function request(path, { method = "GET", body, auth = true, timeoutMs = 20000, raw = false } = {}) {
  if (!BASE_URL) {
    throw new ApiError(
      "This build has no backend address. Set VITE_API_URL in your hosting settings and redeploy.",
      0,
      "config"
    );
  }

  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = auth ? getToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch (error) {
    if (error.name === "AbortError") {
      throw new ApiError("The server took too long to respond. It may be waking up - please try again.", 0, "timeout");
    }
    throw new ApiError("Cannot reach the server. Check your internet connection and try again.", 0, "network");
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    let detail = null;
    try {
      detail = readableDetail((await response.json()).detail);
    } catch {
      /* body was not JSON */
    }
    if (response.status === 401 && token && unauthorizedHandler) unauthorizedHandler();
    throw new ApiError(detail || defaultMessage(response.status), response.status);
  }

  return raw ? response : response.json();
}

function query(params = {}) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, value);
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}

const enc = encodeURIComponent;

export const api = {
  // system + auth
  health: () => request("/health", { auth: false, timeoutMs: 10000 }),
  login: (username, password) => request("/auth/login", { method: "POST", body: { username, password }, auth: false }),

  // customer chat
  sendMessage: (sessionId, message) =>
    request("/chat", { method: "POST", body: { session_id: sessionId, message }, auth: false, timeoutMs: 70000 }),
  getChatHistory: (sessionId) => request(`/chat/history/${enc(sessionId)}`, { auth: false }),

  // customer orders + tickets
  listSampleOrders: () => request("/orders/samples", { auth: false }),
  lookupOrder: (orderId) => request(`/orders/${enc(orderId)}`, { auth: false }),
  createPublicTicket: (payload) => request("/tickets/public", { method: "POST", body: payload, auth: false }),
  trackTicket: (payload) => request("/tickets/track", { method: "POST", body: payload, auth: false }),

  // conversations
  listMyConversations: (sessionIds) =>
    request(`/conversations/mine${query({ ids: sessionIds.join(",") })}`, { auth: false }),
  listConversations: () => request("/conversations"),
  getConversation: (sessionId) => request(`/conversations/${enc(sessionId)}`),

  // staff: tickets
  listTickets: (filters) => request(`/tickets${query(filters)}`),
  getTicket: (ticketId) => request(`/tickets/${enc(ticketId)}`),
  createTicket: (payload) => request("/tickets", { method: "POST", body: payload }),
  updateTicket: (ticketId, changes) => request(`/tickets/${enc(ticketId)}`, { method: "PATCH", body: changes }),
  addTicketNote: (ticketId, text, internal) =>
    request(`/tickets/${enc(ticketId)}/notes`, { method: "POST", body: { text, internal } }),
  exportTicketsCsv: async (filters) => {
    const response = await request(`/tickets/export/csv${query(filters)}`, { raw: true, timeoutMs: 30000 });
    return response.blob();
  },

  // staff: dashboard
  getDashboard: () => request("/dashboard/overview"),

  // admin: knowledge base
  getKnowledgeBase: () => request("/kb"),
  createFaq: (payload) => request("/kb/faqs", { method: "POST", body: payload, timeoutMs: 60000 }),
  updateFaq: (id, payload) => request(`/kb/faqs/${id}`, { method: "PUT", body: payload, timeoutMs: 60000 }),
  deleteFaq: (id) => request(`/kb/faqs/${id}`, { method: "DELETE", timeoutMs: 60000 }),
  rebuildIndex: () => request("/kb/rebuild", { method: "POST", timeoutMs: 90000 }),
};

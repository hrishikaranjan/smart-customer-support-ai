/** Persists the staff login (token + role) in localStorage. Customers never log in. */
const KEY = "smartsupport_staff_session";

export function loadSession() {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveSession(session) {
  localStorage.setItem(KEY, JSON.stringify(session));
}

export function clearSession() {
  localStorage.removeItem(KEY);
}

export function getToken() {
  return loadSession()?.token || null;
}

import { useCallback, useState } from "react";
import { getCurrentSessionId, setCurrentSessionId, startNewSession } from "../services/sessions.js";

/** The customer's current chat session id (kept in localStorage; memory lives on the server). */
export function useSessionId() {
  const [sessionId, setSessionId] = useState(() => getCurrentSessionId());

  const startNew = useCallback(() => {
    const id = startNewSession();
    setSessionId(id);
    return id;
  }, []);

  const switchTo = useCallback((id) => {
    setCurrentSessionId(id);
    setSessionId(id);
  }, []);

  return { sessionId, startNew, switchTo };
}

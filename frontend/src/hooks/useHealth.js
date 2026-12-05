import { useEffect, useState } from "react";
import { api } from "../services/api.js";

/** Real backend status for the sidebar indicator (not a hard-coded "online"). */
export function useHealth(intervalMs = 60000) {
  const [health, setHealth] = useState({ level: "checking", text: "Checking server..." });

  useEffect(() => {
    let alive = true;
    async function check() {
      try {
        const result = await api.health();
        if (!alive) return;
        const kb = result.knowledge_base || {};
        if (!result.gemini_configured) setHealth({ level: "bad", text: "AI key missing on server" });
        else if (kb.ready) setHealth({ level: "ok", text: "AI assistant online" });
        else if (kb.building) setHealth({ level: "warn", text: "Knowledge base loading..." });
        else setHealth({ level: "warn", text: "AI online, knowledge base not ready" });
      } catch {
        if (alive) setHealth({ level: "bad", text: "Server unreachable" });
      }
    }
    check();
    const timer = setInterval(check, intervalMs);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [intervalMs]);

  return health;
}

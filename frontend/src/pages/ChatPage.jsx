import { useCallback, useEffect, useRef, useState } from "react";
import ChatWindow from "../components/ChatWindow.jsx";
import MessageInput from "../components/MessageInput.jsx";
import Header from "../components/Header.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import { useSessionId } from "../hooks/useSessionId.js";
import { api } from "../services/api.js";
import { parseServerDate } from "../utils/date.js";

let idCounter = 0;
const nextId = () => ++idCounter;

export default function ChatPage({ onMenuClick }) {
  const { sessionId, startNew } = useSessionId();
  const [messages, setMessages] = useState([]);
  const [isTyping, setIsTyping] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const lastUserText = useRef("");

  // Restore this session's conversation from the server (survives refresh, "Continue conversation").
  useEffect(() => {
    let cancelled = false;
    setLoadingHistory(true);
    setHistoryError("");
    setMessages([]);
    api.getChatHistory(sessionId)
      .then((rows) => {
        if (cancelled) return;
        setMessages(rows.map((row) => ({
          id: nextId(), role: row.role, content: row.content, cards: row.cards || [],
          sources: row.sources || [], timestamp: parseServerDate(row.created_at),
        })));
      })
      .catch((error) => !cancelled && setHistoryError(error.message))
      .finally(() => !cancelled && setLoadingHistory(false));
    return () => { cancelled = true; };
  }, [sessionId]);

  const sendMessage = useCallback(async (text, { isRetry = false } = {}) => {
    lastUserText.current = text;
    if (isRetry) {
      setMessages((previous) => previous.filter((message) => !message.isError));
    } else {
      setMessages((previous) => [...previous, {
        id: nextId(), role: "user", content: text, cards: [], sources: [], timestamp: new Date(),
      }]);
    }
    setIsTyping(true);
    try {
      const result = await api.sendMessage(sessionId, text);
      setMessages((previous) => [...previous, {
        id: nextId(), role: "assistant", content: result.reply, cards: result.cards || [],
        sources: result.sources || [], timestamp: new Date(),
      }]);
    } catch (error) {
      setMessages((previous) => [...previous, {
        id: nextId(), role: "assistant", isError: true, cards: [], sources: [], timestamp: new Date(),
        content: error.message || "Something went wrong. Please try again.",
      }]);
    } finally {
      setIsTyping(false);
    }
  }, [sessionId]);

  function clearChat() {
    if (messages.length > 0 &&
        !window.confirm("Start a new conversation? This one stays available under Conversations.")) return;
    startNew();
  }

  return (
    <div className="chat-page">
      <Header
        title="Support Chat"
        subtitle="Ask Ava about orders, refunds, shipping or policies"
        onMenuClick={onMenuClick}
        actions={<button className="btn btn-outline btn-small" onClick={clearChat} disabled={isTyping}>Clear chat</button>}
      />
      <ErrorBanner message={historyError && `Could not load your earlier messages: ${historyError}`} />
      <ChatWindow messages={messages} isTyping={isTyping} loading={loadingHistory}
                  onPickSuggestion={(text) => sendMessage(text)}
                  onRetry={() => sendMessage(lastUserText.current, { isRetry: true })} />
      <MessageInput onSend={(text) => sendMessage(text)} disabled={isTyping || loadingHistory} />
    </div>
  );
}

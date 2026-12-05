import { useEffect, useRef } from "react";
import ChatMessage from "./ChatMessage.jsx";
import TypingIndicator from "./TypingIndicator.jsx";
import SuggestedQuestions from "./SuggestedQuestions.jsx";
import LoadingSpinner from "./LoadingSpinner.jsx";
import Icon from "./Icon.jsx";

export default function ChatWindow({ messages, isTyping, loading, onPickSuggestion, onRetry }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  if (loading) {
    return <div className="chat-scroll"><LoadingSpinner label="Loading your conversation..." /></div>;
  }

  if (messages.length === 0) {
    return (
      <div className="chat-scroll">
        <div className="chat-empty">
          <div className="chat-empty-icon"><Icon name="chat" size={22} /></div>
          <h2>Hi, I'm Ava</h2>
          <p>Your ShopEase support assistant. Ask about an order, refund, shipping or a policy - or try one of these:</p>
          <SuggestedQuestions onPick={onPickSuggestion} />
        </div>
      </div>
    );
  }

  return (
    <div className="chat-scroll">
      <div className="chat-thread">
        {messages.map((message) => (
          <ChatMessage key={message.id} role={message.role} content={message.content} cards={message.cards}
                       sources={message.sources} isError={message.isError} timestamp={message.timestamp}
                       onRetry={message.isError ? onRetry : undefined} />
        ))}
        {isTyping && (
          <div className="chat-row ai">
            <div className="avatar ai">Ava</div>
            <div className="bubble-col">
              <div className="bubble ai"><TypingIndicator /></div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}

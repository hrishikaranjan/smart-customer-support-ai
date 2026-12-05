import OrderCard from "./OrderCard.jsx";
import RefundCard from "./RefundCard.jsx";
import TicketCard from "./TicketCard.jsx";
import { formatTime } from "../utils/date.js";

const CARD_COMPONENTS = { order: OrderCard, refund: RefundCard, ticket: TicketCard };

export default function ChatMessage({ role, content, cards = [], sources = [], isError, timestamp, onRetry }) {
  const isUser = role === "user";
  return (
    <div className={`chat-row ${isUser ? "user" : "ai"}`}>
      <div className={`avatar ${isUser ? "user" : "ai"}`}>{isUser ? "You" : "Ava"}</div>
      <div className="bubble-col">
        <div className={`bubble ${isUser ? "user" : "ai"} ${isError ? "error" : ""}`}>{content}</div>
        {isError && onRetry && (
          <button className="btn btn-outline btn-small retry-btn" onClick={onRetry}>Try again</button>
        )}
        {cards.map((card, index) => {
          const Card = CARD_COMPONENTS[card.type];
          return Card ? <Card key={index} data={card.data} /> : null;
        })}
        {sources.length > 0 && (
          <div className="source-chips" title="Knowledge-base entries used for this answer">
            <span>Sources:</span>
            {sources.map((source) => <span key={source} className="source-chip">{source.replace(/_/g, " ")}</span>)}
          </div>
        )}
        <div className="msg-meta">{formatTime(timestamp)}</div>
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import Header from "../components/Header.jsx";
import OrderCard from "../components/OrderCard.jsx";
import RefundCard from "../components/RefundCard.jsx";
import OrderProgress from "../components/OrderProgress.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import { api } from "../services/api.js";

export default function OrdersPage({ onMenuClick }) {
  const [orderId, setOrderId] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [samples, setSamples] = useState([]);

  useEffect(() => {
    api.listSampleOrders().then(setSamples).catch(() => setSamples([]));
  }, []);

  async function lookup(id) {
    const value = id.trim();
    if (!value) {
      setError("Enter an order ID, for example ORD1001.");
      return;
    }
    setLoading(true);
    setError("");
    setResult(null);
    try {
      setResult(await api.lookupOrder(value));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-shell">
      <Header title="Track Order" subtitle="Check status, shipping and delivery of an order" onMenuClick={onMenuClick} />
      <div className="page-scroll">
        <div className="page-inner narrow">
          <div className="notice notice-info">
          </div>

          <form className="inline-form" onSubmit={(event) => { event.preventDefault(); lookup(orderId); }}>
            <input value={orderId} onChange={(event) => setOrderId(event.target.value)} placeholder="Order ID, e.g. ORD1001"
                   aria-label="Order ID" maxLength={11} />
            <button className="btn btn-primary" disabled={loading}>{loading ? "Searching..." : "Check order"}</button>
          </form>

          {samples.length > 0 && (
            <div className="chip-row">
              <span className="muted">Try a sample order:</span>
              {samples.map((sample) => (
                <button key={sample.order_id} className="chip" onClick={() => { setOrderId(sample.order_id); lookup(sample.order_id); }}>
                  {sample.order_id} · {sample.product}
                </button>
              ))}
            </div>
          )}

          <ErrorBanner message={error} />
          {loading && <LoadingSpinner label="Looking up your order..." />}

          {result && (
            <div className="result-stack">
              <OrderProgress status={result.order.status} />
              <OrderCard data={result.order} />
              {result.refund && <RefundCard data={result.refund} />}
              <p className="muted">{result.notice}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

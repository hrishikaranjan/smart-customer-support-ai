const STEPS = ["Processing", "Shipped", "Delivered"];

/** Shows how far an order has progressed. Cancelled orders get their own notice. */
export default function OrderProgress({ status }) {
  if (status === "Cancelled") {
    return <div className="notice notice-warn">This order was cancelled.</div>;
  }
  const current = STEPS.indexOf(status);
  return (
    <ol className="stepper" aria-label="Order progress">
      {STEPS.map((step, index) => (
        <li key={step} className={index < current ? "done" : index === current ? "current" : ""}>
          <span className="step-dot">{index < current ? "✓" : index + 1}</span>
          <span className="step-label">{step}</span>
        </li>
      ))}
    </ol>
  );
}

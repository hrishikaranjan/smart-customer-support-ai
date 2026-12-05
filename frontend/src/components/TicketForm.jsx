import { useState } from "react";
import ErrorBanner from "./ErrorBanner.jsx";

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const ORDER_ID = /^[A-Za-z]{3}\d{3,8}$/;

/**
 * Shared ticket form: the customer "create ticket" page and the staff "New ticket" dialog.
 * Validation mirrors the backend rules; server errors are shown too.
 * onSubmit(payload) must return a promise; the parent decides what happens on success.
 */
export default function TicketForm({ showPriority = false, submitLabel = "Create ticket", onSubmit, onCancel }) {
  const [values, setValues] = useState({
    customer_name: "", customer_email: "", order_id: "", subject: "", issue: "", priority: "Medium",
  });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const set = (field) => (event) => setValues((previous) => ({ ...previous, [field]: event.target.value }));

  function validate() {
    const found = {};
    if (values.customer_name.trim().length < 2) found.customer_name = "Enter the customer's name (at least 2 characters).";
    if (!EMAIL.test(values.customer_email.trim())) found.customer_email = "Enter a valid email address.";
    if (values.order_id.trim() && !ORDER_ID.test(values.order_id.trim())) found.order_id = "Order IDs look like ORD1001.";
    if (values.subject.trim().length < 3) found.subject = "Enter a short subject (at least 3 characters).";
    if (values.issue.trim().length < 10) found.issue = "Describe the problem in at least 10 characters.";
    setErrors(found);
    return Object.keys(found).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setServerError("");
    if (!validate()) return;
    const payload = {
      customer_name: values.customer_name.trim(),
      customer_email: values.customer_email.trim(),
      subject: values.subject.trim(),
      issue: values.issue.trim(),
    };
    if (values.order_id.trim()) payload.order_id = values.order_id.trim();
    if (showPriority) payload.priority = values.priority;

    setSubmitting(true);
    try {
      await onSubmit(payload);
    } catch (error) {
      setServerError(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  const field = (name, label, input) => (
    <label className="form-field">
      <span>{label}</span>
      {input}
      {errors[name] && <small className="field-error">{errors[name]}</small>}
    </label>
  );

  return (
    <form className="form-grid" onSubmit={handleSubmit} noValidate>
      <ErrorBanner message={serverError} />
      <div className="form-row">
        {field("customer_name", "Name", <input value={values.customer_name} onChange={set("customer_name")} maxLength={80} autoComplete="name" />)}
        {field("customer_email", "Email", <input type="email" value={values.customer_email} onChange={set("customer_email")} maxLength={120} autoComplete="email" />)}
      </div>
      <div className="form-row">
        {field("order_id", "Order ID (optional)", <input value={values.order_id} onChange={set("order_id")} placeholder="ORD1001" maxLength={11} />)}
        {showPriority && field("priority", "Priority",
          <select value={values.priority} onChange={set("priority")}>
            <option>Low</option><option>Medium</option><option>High</option>
          </select>)}
      </div>
      {field("subject", "Subject", <input value={values.subject} onChange={set("subject")} maxLength={120} />)}
      {field("issue", "What happened?", <textarea rows={4} value={values.issue} onChange={set("issue")} maxLength={2000} />)}
      <div className="form-actions">
        {onCancel && <button type="button" className="btn btn-outline" onClick={onCancel}>Cancel</button>}
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? "Saving..." : submitLabel}
        </button>
      </div>
    </form>
  );
}

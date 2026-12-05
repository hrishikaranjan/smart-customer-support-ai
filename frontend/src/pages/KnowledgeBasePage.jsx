import { useCallback, useEffect, useState } from "react";
import Header from "../components/Header.jsx";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import Modal from "../components/Modal.jsx";
import { api } from "../services/api.js";
import { formatDateTime } from "../utils/date.js";

function FaqForm({ initial, onSubmit, onCancel }) {
  const [title, setTitle] = useState(initial?.title || "");
  const [content, setContent] = useState(initial?.content || "");
  const [category, setCategory] = useState(initial?.category || "");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(event) {
    event.preventDefault();
    if (title.trim().length < 5) return setError("The question needs at least 5 characters.");
    if (content.trim().length < 10) return setError("The answer needs at least 10 characters.");
    setSaving(true);
    setError("");
    try {
      await onSubmit({ title: title.trim(), content: content.trim(), category: category.trim() || null });
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <form className="form-grid" onSubmit={submit} noValidate>
      <ErrorBanner message={error} />
      <label className="form-field"><span>Question</span>
        <input value={title} onChange={(event) => setTitle(event.target.value)} maxLength={200} /></label>
      <label className="form-field"><span>Answer</span>
        <textarea rows={5} value={content} onChange={(event) => setContent(event.target.value)} maxLength={4000} /></label>
      <label className="form-field"><span>Category (optional)</span>
        <input value={category} onChange={(event) => setCategory(event.target.value)} maxLength={60} /></label>
      <p className="muted small">Saving rebuilds the search index so Ava uses the new answer. This can take a few seconds.</p>
      <div className="form-actions">
        <button type="button" className="btn btn-outline" onClick={onCancel} disabled={saving}>Cancel</button>
        <button className="btn btn-primary" disabled={saving}>{saving ? "Saving and indexing..." : "Save FAQ"}</button>
      </div>
    </form>
  );
}

export default function KnowledgeBasePage({ onMenuClick }) {
  const [kb, setKb] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(null); // { ok: boolean, text: string }
  const [editing, setEditing] = useState(null); // null | "new" | faq object
  const [rebuilding, setRebuilding] = useState(false);
  const [openPolicy, setOpenPolicy] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setKb(await api.getKnowledgeBase());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function saveFaq(payload) {
    const result = editing === "new" ? await api.createFaq(payload) : await api.updateFaq(editing.id, payload);
    setEditing(null);
    setNotice({ ok: result.index_updated, text: result.message });
    load();
  }

  async function deleteFaq(faq) {
    if (!window.confirm(`Delete this FAQ?\n\n${faq.title}`)) return;
    setError("");
    try {
      const result = await api.deleteFaq(faq.id);
      setNotice({ ok: result.index_updated, text: result.message });
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function rebuild() {
    setRebuilding(true);
    setError("");
    setNotice(null);
    try {
      await api.rebuildIndex();
      setNotice({ ok: true, text: "The search index was rebuilt from the current knowledge base." });
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setRebuilding(false);
    }
  }

  const index = kb?.index;

  return (
    <div className="page-shell">
      <Header title="Knowledge Base" subtitle="Manage what Ava is allowed to answer from" onMenuClick={onMenuClick}
              actions={<button className="btn btn-primary btn-small" onClick={() => setEditing("new")}>Add FAQ</button>} />
      <div className="page-scroll">
        <div className="page-inner">
          <ErrorBanner message={error} onRetry={load} />
          {notice && <div className={`notice ${notice.ok ? "notice-ok" : "notice-warn"}`}>{notice.text}</div>}
          {loading && !kb && <LoadingSpinner label="Loading knowledge base..." />}

          {kb && (
            <>
              <section className="panel index-panel">
                <div>
                  <h3>Search index</h3>
                  <div className="muted">
                    {index.ready ? `${index.chunk_count} passages indexed` : "No index built yet"}
                    {index.built_at && ` · built ${formatDateTime(index.built_at)}`}
                  </div>
                  {index.stale && <div className="notice notice-warn inline">The index is out of date - rebuild it.</div>}
                  {index.building && <div className="muted">Rebuilding right now...</div>}
                  {index.error && <div className="field-error">Last error: {index.error}</div>}
                </div>
                <button className="btn btn-outline" onClick={rebuild} disabled={rebuilding || index.building}>
                  {rebuilding ? "Rebuilding..." : "Rebuild index"}
                </button>
              </section>

              <div className="page-heading"><div><h2>FAQ entries</h2>
                <p>Editable. Every change is saved to the database and re-indexed.</p></div></div>
              {kb.faqs.length === 0 ? (
                <EmptyState title="No FAQ entries" description="Add an FAQ so Ava can answer common questions." />
              ) : (
                <div className="data-table-wrap table-scroll">
                  <table className="data-table static">
                    <thead><tr><th>Question</th><th>Answer</th><th>Category</th><th>Updated</th><th /></tr></thead>
                    <tbody>
                      {kb.faqs.map((faq) => (
                        <tr key={faq.id}>
                          <td>{faq.title}</td>
                          <td className="muted">{faq.content.length > 110 ? `${faq.content.slice(0, 110)}…` : faq.content}</td>
                          <td>{faq.category || "—"}</td>
                          <td className="mono">{faq.updated_at ? formatDateTime(faq.updated_at) : "—"}</td>
                          <td className="row-actions">
                            <button className="btn btn-outline btn-small" onClick={() => setEditing(faq)}>Edit</button>
                            <button className="btn btn-outline btn-small danger" onClick={() => deleteFaq(faq)}>Delete</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="page-heading"><div><h2>Policy documents</h2>
                <p>Read-only here. Edit the .txt files in backend/knowledge_base and rebuild the index.</p></div></div>
              <ul className="simple-list">
                {kb.policies.map((doc) => (
                  <li key={doc.name} className="column">
                    <div className="row-between">
                      <span><span className="mono">{doc.name}</span> <span className="muted">· {doc.characters} characters</span></span>
                      <button className="btn btn-outline btn-small" onClick={() => setOpenPolicy(openPolicy === doc.name ? null : doc.name)}>
                        {openPolicy === doc.name ? "Hide" : "View"}
                      </button>
                    </div>
                    {openPolicy === doc.name && <pre className="policy-text">{doc.content}</pre>}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      </div>

      {editing && (
        <Modal title={editing === "new" ? "Add FAQ" : "Edit FAQ"} onClose={() => setEditing(null)}>
          <FaqForm initial={editing === "new" ? null : editing} onSubmit={saveFaq} onCancel={() => setEditing(null)} />
        </Modal>
      )}
    </div>
  );
}

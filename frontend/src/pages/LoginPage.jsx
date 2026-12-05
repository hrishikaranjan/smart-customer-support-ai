import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function LoginPage({ onMenuClick }) {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const destination = location.state?.from || "/dashboard";
  if (user) return <Navigate to={destination} replace />;

  async function submit(event) {
    event.preventDefault();
    if (!username.trim() || !password) return setError("Enter your username and password.");
    setSubmitting(true);
    setError("");
    try {
      await login(username.trim(), password);
      navigate(destination, { replace: true });
    } catch (err) {
      setError(err.message);
      setSubmitting(false);
    }
  }

  return (
    <div className="page-shell">
      <Header title="Staff login" subtitle="For support agents and administrators" onMenuClick={onMenuClick} />
      <div className="page-scroll">
        <div className="page-inner narrow">
          <form className="panel form-grid login-card" onSubmit={submit} noValidate>
            <h2>Sign in</h2>
            <ErrorBanner message={error} />
            <label className="form-field"><span>Username</span>
              <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" autoFocus /></label>
            <label className="form-field"><span>Password</span>
              <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" /></label>
            <button className="btn btn-primary" disabled={submitting}>{submitting ? "Signing in..." : "Sign in"}</button>
            {import.meta.env.DEV && (
              <p className="muted small">Local demo accounts: admin / admin123 and agent / agent123 (change them in backend/.env).</p>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}

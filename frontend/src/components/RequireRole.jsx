import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import EmptyState from "./EmptyState.jsx";

/** Route guard: not logged in -> /login, wrong role -> "access denied". */
export default function RequireRole({ roles, children }) {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (!roles.includes(user.role)) {
    return (
      <div className="page-inner">
        <EmptyState title="Access denied" description="Your account does not have permission to open this page." />
      </div>
    );
  }
  return children;
}

import { NavLink, useNavigate } from "react-router-dom";
import Icon from "./Icon.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useHealth } from "../hooks/useHealth.js";

const CUSTOMER_LINKS = [
  { to: "/", label: "Support Chat", icon: "chat", end: true },
  { to: "/orders", label: "Track Order", icon: "box" },
  { to: "/support", label: "My Tickets", icon: "ticket" },
  { to: "/history", label: "Conversations", icon: "history" },
];
const STAFF_LINKS = [
  { to: "/dashboard", label: "Dashboard", icon: "dashboard" },
  { to: "/tickets", label: "Ticket Queue", icon: "ticket" },
];
const ADMIN_LINKS = [{ to: "/knowledge-base", label: "Knowledge Base", icon: "book" }];

function NavGroup({ title, links, onNavigate }) {
  return (
    <>
      <div className="sidebar-group-title">{title}</div>
      <nav className="sidebar-nav">
        {links.map(({ to, label, icon, end }) => (
          <NavLink key={to} to={to} end={end} onClick={onNavigate}
                   className={({ isActive }) => `sidebar-link ${isActive ? "active" : ""}`}>
            <Icon name={icon} />
            {label}
          </NavLink>
        ))}
      </nav>
    </>
  );
}

export default function Sidebar({ mobileOpen, onClose }) {
  const { user, logout, isStaff, isAdmin } = useAuth();
  const health = useHealth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    onClose();
    navigate("/");
  }

  return (
    <>
      {mobileOpen && <div className="sidebar-backdrop" onClick={onClose} />}
      <aside className={`sidebar ${mobileOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <div className="sidebar-brand-mark">SE</div>
          <div className="sidebar-brand-text">
            <strong>ShopEase</strong>
            <span>SmartSupport AI</span>
          </div>
        </div>

        <NavGroup title="Customer" links={CUSTOMER_LINKS} onNavigate={onClose} />
        {isStaff && <NavGroup title="Support team" links={STAFF_LINKS} onNavigate={onClose} />}
        {isAdmin && <NavGroup title="Administration" links={ADMIN_LINKS} onNavigate={onClose} />}

        <div className="sidebar-footer">
          <div className="sidebar-status" title="Live status from the server">
            <span className={`status-dot ${health.level}`} />
            {health.text}
          </div>
          {user ? (
            <div className="sidebar-user">
              <span>{user.username} <em>({user.role})</em></span>
              <button className="link-btn" onClick={handleLogout}>Log out</button>
            </div>
          ) : (
            <NavLink to="/login" className="sidebar-login" onClick={onClose}>Staff login</NavLink>
          )}
        </div>
      </aside>
    </>
  );
}

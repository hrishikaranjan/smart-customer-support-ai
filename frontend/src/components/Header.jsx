import Icon from "./Icon.jsx";

export default function Header({ title, subtitle, onMenuClick, actions }) {
  return (
    <header className="top-header">
      <div className="top-header-left">
        <button className="icon-btn mobile-sidebar-toggle" onClick={onMenuClick} aria-label="Open menu">
          <Icon name="menu" size={18} />
        </button>
        <div>
          <h1>{title}</h1>
          {subtitle && <div className="top-header-sub">{subtitle}</div>}
        </div>
      </div>
      {actions && <div className="top-header-actions">{actions}</div>}
    </header>
  );
}

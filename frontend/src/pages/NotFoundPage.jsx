import { Link } from "react-router-dom";
import Header from "../components/Header.jsx";
import EmptyState from "../components/EmptyState.jsx";

export default function NotFoundPage({ onMenuClick }) {
  return (
    <div className="page-shell">
      <Header title="Page not found" onMenuClick={onMenuClick} />
      <div className="page-inner">
        <EmptyState title="We couldn't find that page" description="The link may be wrong or the page may have moved." />
        <p className="center"><Link to="/" className="btn btn-primary">Back to support chat</Link></p>
      </div>
    </div>
  );
}

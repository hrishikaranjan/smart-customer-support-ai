import { useState } from "react";
import { Route, Routes } from "react-router-dom";
import Sidebar from "./components/Sidebar.jsx";
import RequireRole from "./components/RequireRole.jsx";
import ChatPage from "./pages/ChatPage.jsx";
import OrdersPage from "./pages/OrdersPage.jsx";
import SupportPage from "./pages/SupportPage.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import TicketsPage from "./pages/TicketsPage.jsx";
import KnowledgeBasePage from "./pages/KnowledgeBasePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";

const STAFF = ["agent", "admin"];
const ADMIN = ["admin"];

export default function App() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const openMenu = () => setMobileOpen(true);

  return (
    <div className="app-shell">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />
      <div className="main-column">
        <Routes>
          <Route path="/" element={<ChatPage onMenuClick={openMenu} />} />
          <Route path="/orders" element={<OrdersPage onMenuClick={openMenu} />} />
          <Route path="/support" element={<SupportPage onMenuClick={openMenu} />} />
          <Route path="/history" element={<HistoryPage onMenuClick={openMenu} />} />
          <Route path="/login" element={<LoginPage onMenuClick={openMenu} />} />
          <Route path="/dashboard" element={<RequireRole roles={STAFF}><DashboardPage onMenuClick={openMenu} /></RequireRole>} />
          <Route path="/tickets" element={<RequireRole roles={STAFF}><TicketsPage onMenuClick={openMenu} /></RequireRole>} />
          <Route path="/knowledge-base" element={<RequireRole roles={ADMIN}><KnowledgeBasePage onMenuClick={openMenu} /></RequireRole>} />
          <Route path="*" element={<NotFoundPage onMenuClick={openMenu} />} />
        </Routes>
      </div>
    </div>
  );
}

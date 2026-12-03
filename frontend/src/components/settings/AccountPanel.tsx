import { useState } from "react";
import { Info, LogOut, ShieldAlert } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { logoutAll } from "../../lib/api/auth";
import { messageOf } from "../../lib/api/http";
import { StatusBanner } from "../StatusBanner";

export function AccountPanel() {
  const { logout, user } = useAuth();
  const [error, setError] = useState<string | null>(null);

  const handleLogoutAll = async () => {
    setError(null);
    try {
      await logoutAll();
      logout();
    } catch (err) {
      setError(messageOf(err, "Sign out failed"));
    }
  };

  return (
    <div className="settings-card danger-zone">
      <h2 className="settings-section-title"><ShieldAlert size={18} /> Account</h2>
      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          <Info size={16} style={{ color: "var(--text-secondary)", flexShrink: 0 }} />
          <div>
            <p style={{ fontSize: "0.82rem", color: "var(--text)" }}>
              {user ? `Signed in as ${user.email}` : "NeuroScan AI"}
            </p>
          </div>
        </div>
        {error && <StatusBanner>{error}</StatusBanner>}
        <div className="settings-actions">
          <button className="btn btn-danger" onClick={logout} style={{ width: "auto" }}>
            <LogOut size={16} /> Sign Out
          </button>
          <button className="btn btn-ghost" onClick={handleLogoutAll} style={{ width: "auto" }}>
            <LogOut size={16} /> Sign Out Everywhere
          </button>
        </div>
      </div>
    </div>
  );
}

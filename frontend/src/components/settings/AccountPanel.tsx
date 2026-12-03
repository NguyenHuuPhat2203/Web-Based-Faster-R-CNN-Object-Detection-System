import { useState } from "react";
import { Info, LogOut, ShieldAlert } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { messageOf } from "../../lib/api/http";
import { StatusBanner } from "../StatusBanner";

export function AccountPanel() {
  const { logout, logoutAll, user } = useAuth();
  const [error, setError] = useState<string | null>(null);

  const handleLogoutAll = async () => {
    setError(null);
    try {
      await logoutAll();
    } catch (err) {
      setError(messageOf(err, "Sign out failed"));
    }
  };

  return (
    <div className="settings-card danger-zone">
      <h2 className="settings-section-title"><ShieldAlert size={18} /> Account</h2>
      <div className="account-details">
        <div className="account-identity">
          <Info size={16} />
          <p>{user ? `Signed in as ${user.email}` : "NeuroScan AI"}</p>
        </div>
        {error && <StatusBanner>{error}</StatusBanner>}
        <div className="settings-actions">
          <button className="btn btn-danger" onClick={logout}>
            <LogOut size={16} /> Sign Out
          </button>
          <button className="btn btn-ghost" onClick={handleLogoutAll}>
            <LogOut size={16} /> Sign Out Everywhere
          </button>
        </div>
      </div>
    </div>
  );
}

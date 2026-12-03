import { useState } from "react";
import { LogOut } from "lucide-react";
import { useAuth } from "../../context/useAuth";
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
      setError(messageOf(err, "Signing out everywhere failed. Try again."));
    }
  };

  return (
    <section className="settings-row" aria-labelledby="sessions-title">
      <div className="settings-intro">
        <h2 className="section-title" id="sessions-title">Sign-in</h2>
        <p>
          Signing out everywhere ends every session, this one included. Use it after signing in on
          a shared computer.
        </p>
      </div>
      <div className="settings-form">
        {error && <StatusBanner>{error}</StatusBanner>}
        {user && (
          <dl className="facts settings-facts">
            <dt>Signed in as</dt>
            <dd>{user.email}</dd>
          </dl>
        )}
        <div className="btn-row">
          <button className="btn" onClick={logout}>
            <LogOut size={16} /> Sign out
          </button>
          <button className="btn btn-danger" onClick={handleLogoutAll}>
            Sign out on all devices
          </button>
        </div>
      </div>
    </section>
  );
}

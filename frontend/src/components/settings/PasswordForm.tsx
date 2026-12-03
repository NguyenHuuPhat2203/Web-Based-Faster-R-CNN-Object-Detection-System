import React, { useState } from "react";
import { Lock, Eye, EyeOff } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { messageOf } from "../../lib/api/http";
import { StatusBanner, type FormMessage } from "../StatusBanner";

export function PasswordForm() {
  const { changePassword } = useAuth();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPasswords, setShowPasswords] = useState(false);
  const [msg, setMsg] = useState<FormMessage | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);

    if (newPassword !== confirmPassword) {
      setMsg({ type: "error", text: "Passwords do not match" });
      return;
    }
    if (newPassword.length < 6) {
      setMsg({ type: "error", text: "Password must be at least 6 characters" });
      return;
    }

    setSubmitting(true);
    try {
      await changePassword(currentPassword, newPassword);
      setMsg({ type: "success", text: "Password changed successfully!" });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      setMsg({ type: "error", text: messageOf(err, "Password change failed") });
    } finally {
      setSubmitting(false);
    }
  };

  const fieldType = showPasswords ? "text" : "password";

  return (
    <div className="settings-card">
      <h2 className="settings-section-title"><Lock size={18} /> Change Password</h2>
      {msg && <StatusBanner type={msg.type}>{msg.text}</StatusBanner>}
      <form onSubmit={handleSubmit}>
        <div className="input-group">
          <Lock size={18} />
          <input
            type={fieldType}
            placeholder="Current password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
          />
        </div>
        <div className="input-group">
          <Lock size={18} />
          <input
            type={fieldType}
            placeholder="New password (min 6 chars)"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            minLength={6}
          />
        </div>
        <div className="input-group">
          <Lock size={18} />
          <input
            type={fieldType}
            placeholder="Confirm new password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
          />
        </div>
        <div className="settings-actions">
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting ? "Updating…" : "Update Password"}
          </button>
          <button type="button" className="btn btn-ghost" style={{ width: "auto" }}
            onClick={() => setShowPasswords(!showPasswords)}>
            {showPasswords ? <EyeOff size={18} /> : <Eye size={18} />}
            {showPasswords ? "Hide" : "Show"} Passwords
          </button>
        </div>
      </form>
    </div>
  );
}

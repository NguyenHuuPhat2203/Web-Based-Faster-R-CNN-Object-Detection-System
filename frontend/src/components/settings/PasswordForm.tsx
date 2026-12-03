import React, { useState } from "react";
import { useAuth } from "../../context/useAuth";
import { messageOf } from "../../lib/api/http";
import { Field } from "../Field";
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
      setMsg({ type: "error", text: "The two new passwords do not match." });
      return;
    }
    if (newPassword.length < 6) {
      setMsg({ type: "error", text: "The new password needs at least 6 characters." });
      return;
    }

    setSubmitting(true);
    try {
      await changePassword(currentPassword, newPassword);
      setMsg({ type: "success", text: "Password changed. Your other devices were signed out." });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      setMsg({ type: "error", text: messageOf(err, "The password could not be changed.") });
    } finally {
      setSubmitting(false);
    }
  };

  const fieldType = showPasswords ? "text" : "password";

  return (
    <section className="settings-row" aria-labelledby="password-title">
      <div className="settings-intro">
        <h2 className="section-title" id="password-title">Password</h2>
        <p>Changing it signs you out on every other device.</p>
      </div>
      <form className="settings-form" onSubmit={handleSubmit}>
        {msg && <StatusBanner type={msg.type}>{msg.text}</StatusBanner>}
        <Field
          label="Current password"
          type={fieldType}
          autoComplete="current-password"
          value={currentPassword}
          onChange={(e) => setCurrentPassword(e.target.value)}
          required
        />
        <Field
          label="New password"
          type={fieldType}
          autoComplete="new-password"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          required
          minLength={6}
          hint="At least 6 characters."
        />
        <Field
          label="Repeat new password"
          type={fieldType}
          autoComplete="new-password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          required
        />
        <label className="check">
          <input
            type="checkbox"
            checked={showPasswords}
            onChange={(e) => setShowPasswords(e.target.checked)}
          />
          Show passwords
        </label>
        <div className="btn-row">
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting && <span className="spinner spinner-sm" />}
            {submitting ? "Changing…" : "Change password"}
          </button>
        </div>
      </form>
    </section>
  );
}

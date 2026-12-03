import React, { useState } from "react";
import { User, Mail } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { updateProfile, type ProfileUpdate } from "../../lib/api/auth";
import { messageOf } from "../../lib/api/http";
import { StatusBanner, type FormMessage } from "../StatusBanner";

export function ProfileForm() {
  const { user, setUser } = useAuth();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState<FormMessage | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setSubmitting(true);
    try {
      const data: ProfileUpdate = {};
      if (username.trim()) data.username = username.trim();
      if (email.trim()) data.email = email.trim();
      if (Object.keys(data).length === 0) {
        setMsg({ type: "error", text: "No changes to save." });
        setSubmitting(false);
        return;
      }
      setUser(await updateProfile(data));
      setMsg({ type: "success", text: "Profile updated successfully!" });
      setUsername("");
      setEmail("");
    } catch (err) {
      setMsg({ type: "error", text: messageOf(err, "Update failed") });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="settings-card">
      <h2 className="settings-section-title"><User size={18} /> Profile</h2>
      {msg && <StatusBanner type={msg.type}>{msg.text}</StatusBanner>}
      <form onSubmit={handleSubmit}>
        <div className="input-group">
          <User size={18} />
          <input
            type="text"
            placeholder={`Username${user ? ` (current: ${user.username})` : ""}, leave blank to keep`}
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            minLength={2}
          />
        </div>
        <div className="input-group">
          <Mail size={18} />
          <input
            type="email"
            placeholder={`Email${user ? ` (current: ${user.email})` : ""}, leave blank to keep`}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div className="settings-actions">
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting ? "Saving…" : "Save Changes"}
          </button>
        </div>
      </form>
    </div>
  );
}

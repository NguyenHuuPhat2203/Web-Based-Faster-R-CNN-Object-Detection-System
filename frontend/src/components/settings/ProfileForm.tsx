import React, { useState } from "react";
import { useAuth } from "../../context/useAuth";
import { type ProfileUpdate } from "../../lib/api/auth";
import { messageOf } from "../../lib/api/http";
import { Field } from "../Field";
import { StatusBanner, type FormMessage } from "../StatusBanner";

export function ProfileForm() {
  const { user, updateProfile } = useAuth();
  const [username, setUsername] = useState(user?.username ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [msg, setMsg] = useState<FormMessage | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    // Send only what changed; the server treats a missing field as "keep".
    const data: ProfileUpdate = {};
    if (username.trim() && username.trim() !== user?.username) data.username = username.trim();
    if (email.trim() && email.trim() !== user?.email) data.email = email.trim();
    if (Object.keys(data).length === 0) {
      setMsg({ type: "error", text: "Nothing to save: the name and email are unchanged." });
      return;
    }
    setSubmitting(true);
    try {
      await updateProfile(data);
      setMsg({ type: "success", text: "Profile saved." });
    } catch (err) {
      setMsg({ type: "error", text: messageOf(err, "The profile could not be saved.") });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="settings-row" aria-labelledby="profile-title">
      <div className="settings-intro">
        <h2 className="section-title" id="profile-title">Profile</h2>
        <p>The name in your account menu and the email you sign in with.</p>
      </div>
      <form className="settings-form" onSubmit={handleSubmit}>
        {msg && <StatusBanner type={msg.type}>{msg.text}</StatusBanner>}
        <Field
          label="Name"
          type="text"
          autoComplete="name"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          minLength={2}
        />
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <div className="btn-row">
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting && <span className="spinner spinner-sm" />}
            {submitting ? "Saving…" : "Save profile"}
          </button>
        </div>
      </form>
    </section>
  );
}

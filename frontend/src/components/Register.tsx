import React, { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import { messageOf } from "../lib/api/http";
import { AuthLayout } from "./auth/AuthLayout";
import { Field } from "./Field";
import { StatusBanner } from "./StatusBanner";

export function Register() {
  const { register, isAuth } = useAuth();
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (password !== confirmPassword) {
      setError("The two passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await register(email, username, password);
    } catch (err) {
      setError(messageOf(err, "The account could not be created."));
    } finally {
      setSubmitting(false);
    }
  };

  if (isAuth) return <Navigate to="/" replace />;

  return (
    <AuthLayout>
      <div className="auth-head">
        <h2 className="section-title">Create an account</h2>
        <p className="muted">Your scans, results and PDF reports are kept under this account.</p>
      </div>

      {error && <StatusBanner>{error}</StatusBanner>}

      <form className="auth-fields" onSubmit={handleSubmit}>
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoFocus
        />
        <Field
          label="Name"
          type="text"
          autoComplete="name"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
          minLength={2}
          hint="Shown in your account menu."
        />
        <Field
          label="Password"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={6}
          hint="At least 6 characters."
        />
        <Field
          label="Repeat password"
          type="password"
          autoComplete="new-password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          required
        />
        <button className="btn btn-primary btn-block" type="submit" disabled={submitting}>
          {submitting && <span className="spinner spinner-sm" />}
          {submitting ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="auth-switch">
        Already registered?{" "}
        <Link className="link" to="/login">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}

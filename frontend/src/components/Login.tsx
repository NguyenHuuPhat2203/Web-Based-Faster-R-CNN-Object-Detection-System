import React, { useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import { messageOf } from "../lib/api/http";
import { AuthLayout, GoogleLogo } from "./auth/AuthLayout";
import { Field } from "./Field";
import { StatusBanner } from "./StatusBanner";

export function Login() {
  const { login, startGoogleLogin, isAuth } = useAuth();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from || "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(messageOf(err, "Sign-in failed. Check the email and password."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleGoogle = () => {
    setError("");
    startGoogleLogin().catch((err) => setError(messageOf(err, "Google sign-in could not start.")));
  };

  if (isAuth) return <Navigate to={from} replace />;

  return (
    <AuthLayout>
      <div className="auth-head">
        <h2 className="section-title">Sign in</h2>
        <p className="muted">Use your NeuroScan email and password, or your Google account.</p>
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
          label="Password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        <button className="btn btn-primary btn-block" type="submit" disabled={submitting}>
          {submitting && <span className="spinner spinner-sm" />}
          {submitting ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <div className="auth-divider">or</div>

      <button type="button" className="btn btn-block" onClick={handleGoogle}>
        <GoogleLogo />
        Continue with Google
      </button>

      <p className="auth-switch">
        No account yet?{" "}
        <Link className="link" to="/register">
          Create an account
        </Link>
      </p>
    </AuthLayout>
  );
}

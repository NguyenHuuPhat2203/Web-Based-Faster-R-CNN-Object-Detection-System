import React, { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function OAuthCallback() {
  const { handleOAuthCallback } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    handleOAuthCallback();
    navigate("/", { replace: true });
  }, [handleOAuthCallback, navigate]);

  return (
    <div className="oauth-callback">
      <div className="spinner" />
      <p>Completing sign in…</p>
    </div>
  );
}

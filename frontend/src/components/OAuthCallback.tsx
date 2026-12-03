import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import { Mark } from "./Brand";

export function OAuthCallback() {
  const { handleOAuthCallback } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    handleOAuthCallback();
    navigate("/", { replace: true });
  }, [handleOAuthCallback, navigate]);

  return (
    <div className="splash" role="status">
      <Mark className="brand-mark" />
      <span className="spinner" />
      <p>Finishing Google sign-in…</p>
    </div>
  );
}

import { API_BASE, setTokens } from "../session";
import { errorDetail, jsonInit, requestJson, requestVoid } from "./http";

export interface UserInfo {
  id: number;
  email: string;
  username: string;
  created_at: string;
}

export interface LoginResponse extends UserInfo {
  access_token: string;
  refresh_token: string;
}

async function submitCredentials(
  path: string,
  body: Record<string, string>,
  fallback: string,
): Promise<LoginResponse> {
  const res = await fetch(`${API_BASE}${path}`, jsonInit("POST", body));
  if (!res.ok) throw new Error(await errorDetail(res, fallback));
  const data: LoginResponse = await res.json();
  setTokens(data.access_token, data.refresh_token);
  return data;
}

export function register(
  email: string,
  username: string,
  password: string,
): Promise<LoginResponse> {
  return submitCredentials(
    "/auth/register",
    { email, username, password },
    "Registration failed",
  );
}

export function login(email: string, password: string): Promise<LoginResponse> {
  return submitCredentials("/auth/login", { email, password }, "Login failed");
}

/** Begin the Google OAuth flow: remember the CSRF state, then leave for Google. */
export async function startGoogleLogin(): Promise<void> {
  const res = await fetch(`${API_BASE}/auth/google`, { credentials: "include" });
  if (!res.ok) throw new Error(await errorDetail(res, "Failed to initiate Google login"));
  const data: { redirect_url: string; state: string } = await res.json();
  sessionStorage.setItem("oauth_state", data.state);
  window.location.href = data.redirect_url;
}

export function fetchCurrentUser(): Promise<UserInfo> {
  return requestJson("/auth/me", "Failed to load profile");
}

export interface ProfileUpdate {
  username?: string;
  email?: string;
}

export function updateProfile(data: ProfileUpdate): Promise<UserInfo> {
  return requestJson("/auth/profile", "Update failed", jsonInit("PUT", data));
}

/** Revoke every session of the current user on the server, this one included. */
export function logoutAll(): Promise<void> {
  return requestVoid("/auth/logout-all", "Sign out failed", { method: "POST" });
}

export async function changePassword(
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  const data = await requestJson<{ access_token: string; refresh_token: string }>(
    "/auth/password",
    "Password change failed",
    jsonInit("PUT", { current_password: currentPassword, new_password: newPassword }),
  );
  setTokens(data.access_token, data.refresh_token);
}

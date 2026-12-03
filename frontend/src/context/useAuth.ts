import { createContext, useContext } from "react";
import type { ProfileUpdate, UserInfo } from "../lib/api/auth";

export interface AuthState {
  isAuth: boolean;
  loading: boolean; // true while we check / refresh on mount
}

export interface AuthContextValue extends AuthState {
  user: UserInfo | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, username: string, password: string) => Promise<void>;
  startGoogleLogin: () => Promise<void>;
  signOut: () => void;
  /** Revoke every session of the user on the server, then sign out locally. */
  signOutEverywhere: () => Promise<void>;
  handleOAuthCallback: () => void;
  /** Saves the profile and keeps `user` in sync with the server's answer. */
  updateProfile: (data: ProfileUpdate) => Promise<void>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

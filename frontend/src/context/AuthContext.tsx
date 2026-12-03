import { useState, useEffect, useCallback, type ReactNode } from "react";
import {
  isAuthenticated,
  logout as apiLogout,
  processOAuthTokens,
  refreshTokens,
} from "../lib/session";
import {
  changePassword as apiChangePassword,
  fetchCurrentUser,
  login as apiLogin,
  logoutAll as apiLogoutAll,
  register as apiRegister,
  startGoogleLogin as apiStartGoogleLogin,
  updateProfile as apiUpdateProfile,
  type ProfileUpdate,
  type UserInfo,
} from "../lib/api/auth";
import { AuthContext, type AuthState } from "./useAuth";

export function AuthProvider({ children }: { children: ReactNode }) {
  // Without a stored token there is nothing to validate, so no loading phase.
  const [state, setState] = useState<AuthState>(() => ({
    isAuth: false,
    loading: isAuthenticated(),
  }));
  const [user, setUser] = useState<UserInfo | null>(null);

  // On mount: if we have a token, try to refresh it (validates it's still good)
  useEffect(() => {
    if (!isAuthenticated()) return;
    refreshTokens()
      .then((ok) => {
        if (!ok) apiLogout();
        setState({ isAuth: ok, loading: false });
      })
      // Server unreachable: the session is not proven dead, keep the tokens.
      .catch(() => setState({ isAuth: true, loading: false }));
  }, []);

  // Load the signed-in user's profile whenever a session becomes active.
  useEffect(() => {
    if (!state.isAuth) return;
    let cancelled = false;
    fetchCurrentUser()
      .then((u) => {
        if (!cancelled) setUser(u);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [state.isAuth]);

  const clearSession = useCallback(() => {
    setState({ isAuth: false, loading: false });
    setUser(null);
  }, []);

  // Session died mid-request (refresh failed in authFetch) → force the signed-out state
  // so RequireAuth redirects to /login.
  useEffect(() => {
    window.addEventListener("auth:expired", clearSession);
    return () => window.removeEventListener("auth:expired", clearSession);
  }, [clearSession]);

  const login = useCallback(async (email: string, password: string) => {
    await apiLogin(email, password);
    setState({ isAuth: true, loading: false });
  }, []);

  const register = useCallback(
    async (email: string, username: string, password: string) => {
      await apiRegister(email, username, password);
      setState({ isAuth: true, loading: false });
    },
    [],
  );

  const signOut = useCallback(() => {
    apiLogout();
    clearSession();
  }, [clearSession]);

  const signOutEverywhere = useCallback(async () => {
    await apiLogoutAll();
    signOut();
  }, [signOut]);

  const updateProfile = useCallback(async (data: ProfileUpdate) => {
    setUser(await apiUpdateProfile(data));
  }, []);

  const handleOAuthCallback = useCallback(() => {
    // Rejected callbacks (bad state, or a StrictMode re-run after the fragment
    // was consumed) must not clobber an already-established session.
    if (processOAuthTokens()) setState({ isAuth: true, loading: false });
  }, []);

  return (
    <AuthContext.Provider
      value={{
        ...state,
        user,
        login,
        register,
        startGoogleLogin: apiStartGoogleLogin,
        signOut,
        signOutEverywhere,
        handleOAuthCallback,
        updateProfile,
        changePassword: apiChangePassword,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

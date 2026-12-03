import type { ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./context/useAuth";
import { Login } from "./components/Login";
import { Register } from "./components/Register";
import { OAuthCallback } from "./components/OAuthCallback";
import { DashboardLayout } from "./components/DashboardLayout";
import { DashboardHome } from "./components/DashboardHome";
import { Detector } from "./components/Detector";
import { CaseViewer } from "./components/CaseViewer";
import { History } from "./components/History";
import { Settings } from "./components/Settings";
import { Mark } from "./components/Mark";

function LoadingScreen() {
  return (
    <div className="splash" role="status">
      <Mark className="brand-mark" />
      <span className="spinner" />
      <span className="visually-hidden">Loading NeuroScan</span>
    </div>
  );
}

/** Redirect to /login when unauthenticated, remembering the intended destination. */
function RequireAuth({ children }: { children: ReactNode }) {
  const { isAuth, loading } = useAuth();
  const location = useLocation();

  if (loading) return <LoadingScreen />;
  if (!isAuth) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname + location.search }}
      />
    );
  }
  return <>{children}</>;
}

function App() {
  const { loading } = useAuth();
  if (loading) return <LoadingScreen />;

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/oauth-callback" element={<OAuthCallback />} />

      <Route
        path="/"
        element={
          <RequireAuth>
            <DashboardLayout />
          </RequireAuth>
        }
      >
        <Route index element={<DashboardHome />} />
        <Route path="detector" element={<Detector />} />
        <Route path="history" element={<History />} />
        <Route path="case-viewer" element={<CaseViewer />} />
        <Route path="settings" element={<Settings />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;

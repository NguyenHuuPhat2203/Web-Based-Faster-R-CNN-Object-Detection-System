import { useAuth } from "../context/useAuth";
import { ProfileForm } from "./settings/ProfileForm";
import { PasswordForm } from "./settings/PasswordForm";
import { SessionsPanel } from "./settings/SessionsPanel";

export function Settings() {
  const { user } = useAuth();
  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1 className="page-title">Settings</h1>
          <p className="lede">Your profile, your password and where you are signed in.</p>
        </div>
      </header>
      <div className="settings">
        {/* Remount once the profile arrives so the fields start from the saved values. */}
        <ProfileForm key={user?.id ?? "loading"} />
        <PasswordForm />
        <SessionsPanel />
      </div>
    </div>
  );
}

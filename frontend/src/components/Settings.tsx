import { ProfileForm } from "./settings/ProfileForm";
import { PasswordForm } from "./settings/PasswordForm";
import { AccountPanel } from "./settings/AccountPanel";

export function Settings() {
  return (
    <div className="page-container">
      <h1 className="page-title">Settings</h1>
      <ProfileForm />
      <PasswordForm />
      <AccountPanel />
    </div>
  );
}

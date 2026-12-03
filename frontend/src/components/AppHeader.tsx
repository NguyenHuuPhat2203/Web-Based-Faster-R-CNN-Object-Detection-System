import { useCallback, useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { LogOut, Menu, Settings as SettingsIcon, X } from "lucide-react";
import { useAuth } from "../context/useAuth";
import { Brand } from "./Brand";

const NAV: { to: string; end?: boolean; label: string }[] = [
  { to: "/", end: true, label: "Overview" },
  { to: "/detector", label: "Detector" },
  { to: "/history", label: "History" },
  { to: "/case-viewer", label: "3D cases" },
  { to: "/settings", label: "Settings" },
];

/**
 * Open state tied to the page it was opened on: navigating anywhere closes it
 * without an effect that resets state.
 */
function usePageScopedToggle() {
  const { pathname } = useLocation();
  const [openOn, setOpenOn] = useState<string | null>(null);
  const open = openOn === pathname;
  const close = useCallback(() => setOpenOn(null), []);
  return {
    open,
    toggle: () => setOpenOn(open ? null : pathname),
    close,
  };
}

function UserMenu() {
  const { user, signOut } = useAuth();
  const { open, toggle, close } = usePageScopedToggle();
  const ref = useRef<HTMLDivElement>(null);
  const name = user?.username ?? "Account";
  const initials = (user?.username?.trim()[0] ?? "?").toUpperCase();

  useEffect(() => {
    if (!open) return;
    const onPointer = (e: PointerEvent) => {
      if (!ref.current?.contains(e.target as Node)) close();
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    document.addEventListener("pointerdown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open, close]);

  return (
    <div className="user-menu" ref={ref}>
      <button
        className="avatar"
        aria-expanded={open}
        aria-label={`Account: ${name}`}
        onClick={toggle}
      >
        {initials}
      </button>
      {open && (
        <div className="menu-pop">
          <div className="menu-id">
            <p className="menu-name">{name}</p>
            <p className="menu-email" title={user?.email}>{user?.email}</p>
          </div>
          <Link className="menu-item" to="/settings" onClick={close}>
            <SettingsIcon size={16} /> Settings
          </Link>
          <button className="menu-item" onClick={signOut}>
            <LogOut size={16} /> Sign out
          </button>
        </div>
      )}
    </div>
  );
}

export function AppHeader() {
  const { signOut } = useAuth();
  const { pathname } = useLocation();
  const sheet = usePageScopedToggle();

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <a className="skip-link" href="#main">Skip to content</a>
        <Link to="/" className="brand-link" aria-label="NeuroScan overview">
          <Brand />
        </Link>

        <nav className="topnav" aria-label="Main">
          {NAV.map(({ to, end, label }) => (
            <NavLink key={to} to={to} end={end} className="topnav-link">
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="topbar-end">
          {/* The main action where scans are listed; other pages have their own primary button. */}
          {(pathname === "/" || pathname === "/history") && (
            <Link className="btn btn-primary topbar-action" to="/detector">
              Upload a scan
            </Link>
          )}
          <UserMenu />
          <button
            className="btn btn-icon menu-toggle"
            aria-expanded={sheet.open}
            aria-label={sheet.open ? "Close menu" : "Open menu"}
            onClick={sheet.toggle}
          >
            {sheet.open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {sheet.open && (
        <nav className="sheet" aria-label="Main">
          {NAV.map(({ to, end, label }) => (
            <NavLink key={to} to={to} end={end} className="sheet-link" onClick={sheet.close}>
              {label}
            </NavLink>
          ))}
          <button className="sheet-link sheet-signout" onClick={signOut}>
            <LogOut size={18} /> Sign out
          </button>
        </nav>
      )}
    </header>
  );
}

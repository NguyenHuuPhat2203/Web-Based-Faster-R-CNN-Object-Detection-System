import type { ReactNode } from "react";
import { AlertCircle, CheckCircle } from "lucide-react";

export interface FormMessage {
  type: "success" | "error";
  text: string;
}

interface StatusBannerProps {
  type?: "error" | "success";
  /** Adds the bottom margin used when the banner sits above page content. */
  spaced?: boolean;
  /** Trailing control such as Retry or Dismiss. */
  action?: ReactNode;
  children: ReactNode;
}

export function StatusBanner({ type = "error", spaced, action, children }: StatusBannerProps) {
  return (
    <div
      className={`notice notice-${type}${spaced ? " notice-spaced" : ""}`}
      role={type === "error" ? "alert" : "status"}
    >
      {type === "error" ? <AlertCircle size={18} /> : <CheckCircle size={18} />}
      <span>{children}</span>
      {action}
    </div>
  );
}

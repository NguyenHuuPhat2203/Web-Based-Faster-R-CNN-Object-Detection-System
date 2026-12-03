import { requestJson } from "./http";

export interface UserStats {
  total_scans: number;
  total_detections: number;
  scans_this_month: number;
}

export function fetchUserStats(): Promise<UserStats> {
  return requestJson("/auth/stats", "Failed to fetch stats");
}

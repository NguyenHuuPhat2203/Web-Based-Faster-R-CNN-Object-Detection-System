import { useCallback, useEffect, useState } from "react";
import { messageOf } from "./api/http";
import { listImages, type ScanInfo } from "./api/images";
import { fetchUserStats, type UserStats } from "./api/stats";
import { useImageBlobUrls } from "./useImageBlobUrls";

const RECENT_COUNT = 5;

/** Dashboard data: user stats, the most recent scans and their thumbnails. */
export function useDashboard() {
  const [stats, setStats] = useState<UserStats | null>(null);
  const [recentScans, setRecentScans] = useState<ScanInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    Promise.all([fetchUserStats(), listImages()])
      .then(([s, scans]) => {
        setStats(s);
        setRecentScans(scans.slice(0, RECENT_COUNT));
      })
      .catch((err) => setError(messageOf(err, "Failed to load dashboard")))
      .finally(() => setLoading(false));
  }, []);

  // The first load starts from the initial `loading` state; only retries reset it.
  useEffect(load, [load]);

  const reload = useCallback(() => {
    setLoading(true);
    setError("");
    load();
  }, [load]);

  const thumbnails = useImageBlobUrls(recentScans.map((scan) => scan.id));

  return { stats, recentScans, thumbnails, loading, error, reload };
}

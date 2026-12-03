import { useCallback, useEffect, useState } from "react";
import { messageOf } from "./api/http";
import { listImages, type ImageInfo } from "./api/images";
import { fetchUserStats, type UserStats } from "./api/stats";
import { useImageBlobUrls } from "./useImageBlobUrls";

const RECENT_COUNT = 5;

/** Dashboard data: user stats, the most recent scans and their thumbnails. */
export function useDashboard() {
  const [stats, setStats] = useState<UserStats | null>(null);
  const [recentImages, setRecentImages] = useState<ImageInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const reload = useCallback(() => {
    setLoading(true);
    setError("");
    Promise.all([fetchUserStats(), listImages()])
      .then(([s, imgs]) => {
        setStats(s);
        setRecentImages(imgs.slice(0, RECENT_COUNT));
      })
      .catch((err) => setError(messageOf(err, "Failed to load dashboard")))
      .finally(() => setLoading(false));
  }, []);

  useEffect(reload, [reload]);

  const thumbnails = useImageBlobUrls(recentImages.map((img) => img.id));

  return { stats, recentImages, thumbnails, loading, error, reload };
}

import { Link, useOutletContext } from "react-router-dom";
import { imageToPredictionResult } from "../lib/api/images";
import { count, scanDate } from "../lib/format";
import { useDashboard } from "../lib/useDashboard";
import type { LayoutOutletContext } from "./DashboardLayout";
import { FindingLabel, ScanThumb } from "./ScanThumb";
import { StatusBanner } from "./StatusBanner";

export function DashboardHome() {
  const { onViewImage } = useOutletContext<LayoutOutletContext>();
  const { stats, recentImages, thumbnails, loading, error, reload } = useDashboard();

  if (loading) {
    return (
      <div className="page">
        <div className="loading-row" role="status">
          <span className="spinner" /> Loading your scans…
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page">
        <StatusBanner
          action={
            <button className="btn btn-sm" onClick={reload}>
              Try again
            </button>
          }
        >
          {error}
        </StatusBanner>
      </div>
    );
  }

  const scans = stats?.total_scans ?? 0;
  const detections = stats?.total_detections ?? 0;
  const thisMonth = stats?.scans_this_month ?? 0;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1 className="page-title">Overview</h1>
          {scans > 0 && (
            <p className="summary">
              <strong className="num">{count(scans, "scan")}</strong> analyzed with{" "}
              <strong className="num">{count(detections, "detection")}</strong>.{" "}
              <span className="muted">{thisMonth} this month.</span>
            </p>
          )}
        </div>
      </header>

      {recentImages.length === 0 ? (
        <div className="start-grid">
          <section className="empty reticle">
            <h2 className="panel-title">No scans yet</h2>
            <p>
              Upload an MRI slice and the detector boxes every tumor it finds. Each scan stays here
              with its result and a PDF report.
            </p>
            <Link className="btn" to="/detector">
              Open the detector
            </Link>
          </section>
          <section className="empty reticle">
            <h2 className="panel-title">Volumes in 3D</h2>
            <p>
              Open a BraTS 2021 case to turn the brain in 3D with its expert tumor mask, or segment
              it with SwinUNETR.
            </p>
            <Link className="btn" to="/case-viewer">
              Browse 3D cases
            </Link>
          </section>
        </div>
      ) : (
        <section className="block" aria-labelledby="recent-title">
          <div className="block-head">
            <h2 className="section-title" id="recent-title">
              Recent scans
            </h2>
            <Link className="link" to="/history">
              See all scans
            </Link>
          </div>
          <ul className="scan-grid">
            {recentImages.map((img) => (
              <li key={img.id}>
                <button
                  className="scan-tile"
                  onClick={() => onViewImage(img.id, imageToPredictionResult(img))}
                >
                  <ScanThumb image={img} url={thumbnails[img.id]} />
                  <span className="scan-tile-name">{img.original_name}</span>
                  <span className="scan-tile-date">{scanDate(img.uploaded_at)}</span>
                  <FindingLabel image={img} />
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

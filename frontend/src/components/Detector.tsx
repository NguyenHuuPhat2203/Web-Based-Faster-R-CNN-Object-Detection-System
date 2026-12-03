import { useRef } from "react";
import { Upload } from "lucide-react";
import { WebcamCapture } from "./WebcamCapture";
import { ScanViewer } from "./ScanViewer";
import { StatusBanner } from "./StatusBanner";
import { UploadZone } from "./detector/UploadZone";
import { ThresholdRow } from "./detector/ThresholdRow";
import { ScanActions } from "./detector/ScanActions";
import { ResultStats } from "./detector/ResultStats";
import { DetectionMetrics } from "./detector/DetectionMetrics";
import { ScanMetadata } from "./detector/ScanMetadata";
import { ModelControls } from "./detector/ModelControls";
import { summarizeDetections } from "../lib/detections";
import { useDetector } from "../lib/useDetector";

export function Detector() {
  const d = useDetector();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const summary = summarizeDetections(d.results, d.threshold);

  const thresholdRow = <ThresholdRow value={d.threshold} onChange={d.setThreshold} />;

  return (
    <div className="page-container">
      <h1 className="page-title">Brain Tumor Analysis</h1>

      {d.detectError && <StatusBanner spaced>{d.detectError}</StatusBanner>}
      {d.modelsError && <StatusBanner spaced>{d.modelsError}</StatusBanner>}

      <div className="detector-layout">
        {/* ─── Main viewer ─── */}
        <div className="detector-main">
          <div className="glass-card">
            {d.useWebcam ? (
              <>
                <WebcamCapture model={d.model?.model_type ?? null} threshold={d.threshold}
                  onResult={d.acceptResult} onError={d.setDetectError} />
                {thresholdRow}
              </>
            ) : !d.preview ? (
              <UploadZone inputRef={fileInputRef} onFile={d.loadFile} />
            ) : (
              <div className="text-center">
                <ScanViewer key={d.preview} imageUrl={d.preview} results={d.results} threshold={d.threshold} />
                {thresholdRow}
                <ScanActions
                  loading={d.loadingPred}
                  canDetect={!!d.model}
                  hasResults={!!d.results}
                  canDownloadReport={!!d.latestImageId}
                  onReset={d.reset}
                  onDetect={d.detect}
                  onDownloadReport={d.downloadLatestReport}
                />
              </div>
            )}
          </div>

          {d.results && !d.useWebcam && <ResultStats summary={summary} threshold={d.threshold} />}
        </div>

        {/* ─── Right control panel ─── */}
        <div className="detector-sidebar">
          <DetectionMetrics summary={summary} hasResults={!!d.results} />
          <ScanMetadata
            scanId={d.latestImageId}
            fileName={d.imageFileName}
            model={d.results?.model_type || d.model?.model_type || "—"}
            version={d.results?.model_version}
          />
          <ModelControls
            models={d.models}
            model={d.model}
            onModelChange={d.setModel}
            useWebcam={d.useWebcam}
            onToggleWebcam={d.toggleWebcam}
            processing={d.loadingPred}
          />

          {!d.preview && !d.useWebcam && (
            <button
              className="btn btn-primary btn-push-bottom"
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload size={16} /> Upload New Scan
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

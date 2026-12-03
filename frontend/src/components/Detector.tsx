import { WebcamCapture } from "./WebcamCapture";
import { ScanViewer } from "./ScanViewer";
import { StatusBanner } from "./StatusBanner";
import { UploadZone } from "./detector/UploadZone";
import { ModelControls } from "./detector/ModelControls";
import { ThresholdControl } from "./detector/ThresholdControl";
import { ScanActions } from "./detector/ScanActions";
import { Findings } from "./detector/Findings";
import { ScanDetails } from "./detector/ScanDetails";
import { summarizeDetections } from "../lib/detections";
import { useDetector } from "../lib/useDetector";

export function Detector() {
  const d = useDetector();
  const summary = summarizeDetections(d.results, d.threshold);
  // Name the model that produced the shown result, not the one picked since.
  const resultModel = d.models.find((m) => m.model_type === d.results?.model_type) ?? d.model;
  const modelName = resultModel?.display_name ?? "None";
  const version = d.results?.model_version;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1 className="page-title">Detector</h1>
          <p className="lede">
            Load an MRI slice and run a model. Each tumor it finds gets a box and a confidence
            score, and the scan is saved to your history.
          </p>
        </div>
      </header>

      {d.detectError && <StatusBanner spaced>{d.detectError}</StatusBanner>}
      {d.modelsError && <StatusBanner spaced>{d.modelsError}</StatusBanner>}

      <div className="workbench">
        <section className="stage scan-stage" aria-label="Scan">
          {d.useWebcam ? (
            <WebcamCapture
              model={d.model?.model_type ?? null}
              threshold={d.threshold}
              onResult={d.acceptResult}
              onError={d.setDetectError}
            />
          ) : d.preview ? (
            <ScanViewer
              key={d.preview}
              imageUrl={d.preview}
              results={d.results}
              threshold={d.threshold}
              fileName={d.imageFileName}
              scanId={d.latestImageId}
              modelLabel={`${modelName} ${version ?? ""}`.trim()}
            />
          ) : (
            <UploadZone onFile={d.loadFile} />
          )}
        </section>

        <aside className="controls" aria-label="Detection settings and results">
          <ModelControls
            models={d.models}
            model={d.model}
            onModelChange={d.setModel}
            useWebcam={d.useWebcam}
            onToggleWebcam={d.toggleWebcam}
          />
          <ThresholdControl value={d.threshold} onChange={d.setThreshold} />
          {d.preview && !d.useWebcam && (
            <ScanActions
              loading={d.loadingPred}
              canDetect={!!d.model}
              hasResults={!!d.results}
              onReset={d.reset}
              onDetect={d.detect}
            />
          )}
          <Findings results={d.results} summary={summary} threshold={d.threshold} />
          <ScanDetails
            scanId={d.latestImageId}
            fileName={d.imageFileName}
            model={modelName}
            version={version}
            onDownloadReport={d.downloadLatestReport}
          />
        </aside>
      </div>
    </div>
  );
}

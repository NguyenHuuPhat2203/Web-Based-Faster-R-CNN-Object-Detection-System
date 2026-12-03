import { Brain } from "lucide-react";
import { useCaseViewer } from "../lib/useCaseViewer";
import { StatusBanner } from "./StatusBanner";
import { CaseList } from "./caseViewer/CaseList";
import { VolumeCanvas } from "./caseViewer/VolumeCanvas";
import { RegionVolumePanel } from "./caseViewer/RegionVolumePanel";

export function CaseViewer() {
  const v = useCaseViewer();

  return (
    <div className="page-container page-container-wide">
      <h1 className="page-title">
        <Brain size={24} className="text-accent" /> Case Viewer — 3D Tumor Analysis
      </h1>
      <p className="text-muted case-viewer-intro">
        BraTS 2021 sample volumes · multi-region masks (ET · ED · NCR) · real volume in cm³ · drag to rotate in 3D
      </p>

      {v.error && <StatusBanner>{v.error}</StatusBanner>}

      {v.loading && (
        <div className="loading-screen case-viewer-loading">
          <div className="spinner" />
        </div>
      )}

      {!v.loading && !v.selected && <CaseList cases={v.cases} onSelect={v.selectCase} />}

      {v.selected && v.volumes && (
        <div className="case-viewer-layout">
          <VolumeCanvas
            caseId={v.selected.case_id}
            canvasRef={v.canvasRef}
            loadState={v.loadState}
            view3d={v.view3d}
            onSetView={v.setView}
            onBack={v.closeCase}
          />
          <RegionVolumePanel
            volumes={v.volumes}
            maskSource={v.maskSource}
            segState={v.segState}
            maskBusy={v.maskBusy}
            predMetrics={v.predMetrics}
            onSwitchMask={v.switchMask}
            onRunSegmentation={v.runSegmentation}
          />
        </div>
      )}
    </div>
  );
}

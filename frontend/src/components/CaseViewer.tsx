import { ArrowLeft } from "lucide-react";
import { useCaseViewer } from "../lib/useCaseViewer";
import { StatusBanner } from "./StatusBanner";
import { CaseList } from "./caseViewer/CaseList";
import { VolumeCanvas } from "./caseViewer/VolumeCanvas";
import { RegionVolumePanel } from "./caseViewer/RegionVolumePanel";
import { RegionLegend } from "./caseViewer/RegionLegend";

export function CaseViewer() {
  const v = useCaseViewer();

  if (v.selected) {
    const { case_id, slices, volumes_cm3 } = v.selected;
    return (
      <div className="page">
        <header className="page-head">
          <div>
            <button className="back-link" onClick={v.closeCase}>
              <ArrowLeft size={16} /> All cases
            </button>
            <h1 className="page-title">{case_id}</h1>
            <p className="lede">
              {slices} axial slices with {volumes_cm3.total.toFixed(1)} cm³ of tumor in the expert
              mask.
            </p>
          </div>
        </header>

        {v.error && <StatusBanner spaced>{v.error}</StatusBanner>}

        <div className="workbench">
          <VolumeCanvas
            canvasRef={v.canvasRef}
            loadState={v.loadState}
            maskSource={v.maskSource}
            view3d={v.view3d}
            onSetView={v.setView}
          />
          <RegionVolumePanel
            expert={volumes_cm3}
            maskSource={v.maskSource}
            segState={v.segState}
            maskBusy={v.maskBusy}
            predictedMetrics={v.predictedMetrics}
            onSwitchMask={v.switchMask}
            onRunSegmentation={v.runSegmentation}
          />
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1 className="page-title">3D cases</h1>
          <p className="lede">
            BraTS 2021 training volumes with expert tumor masks. Open a case to turn it in 3D, step
            through its slices, or segment it with SwinUNETR and compare the volumes.
          </p>
        </div>
        {v.cases.length > 0 && <RegionLegend />}
      </header>

      {v.error && <StatusBanner spaced>{v.error}</StatusBanner>}

      {v.loading ? (
        <div className="loading-row" role="status">
          <span className="spinner" /> Loading cases…
        </div>
      ) : (
        !v.error &&
        (v.cases.length > 0 ? (
          <CaseList cases={v.cases} onSelect={v.selectCase} />
        ) : (
          <section className="empty reticle">
            <h2 className="panel-title">No cases on this server</h2>
            <p>
              The server reads BraTS 2021 case folders from its case directory. Add case folders
              there and reload this page.
            </p>
          </section>
        ))
      )}
    </div>
  );
}

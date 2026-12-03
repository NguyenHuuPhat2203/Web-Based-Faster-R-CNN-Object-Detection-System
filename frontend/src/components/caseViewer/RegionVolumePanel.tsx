import type { CaseVolume, SegmentationResult } from "../../lib/api/caseViewer";
import type { MaskSource } from "../../lib/niivueCase";
import type { SegState } from "../../lib/useCaseViewer";
import { Segmented } from "../Segmented";
import { REGIONS } from "../../lib/regions";
import { CompositionBar } from "./regions";

const MASKS: { value: MaskSource; label: string }[] = [
  { value: "expert", label: "Expert" },
  { value: "model", label: "SwinUNETR" },
];

interface RegionVolumePanelProps {
  expert: CaseVolume;
  maskSource: MaskSource;
  segState: SegState;
  maskBusy: boolean;
  predMetrics: SegmentationResult | null;
  onSwitchMask: (source: MaskSource) => void;
  onRunSegmentation: () => void;
}

/** Mask switch, region volumes of both masks side by side, and the segmentation trigger. */
export function RegionVolumePanel({
  expert,
  maskSource,
  segState,
  maskBusy,
  predMetrics,
  onSwitchMask,
  onRunSegmentation,
}: RegionVolumePanelProps) {
  const busy = maskBusy || segState === "running";
  const model = predMetrics?.volumes_cm3;
  const cell = (source: MaskSource) => (source === maskSource ? "num shown" : "num");

  return (
    <aside className="controls" aria-label="Tumor regions">
      <section className="control">
        <h2 className="control-title">Mask shown</h2>
        <Segmented
          block
          label="Mask shown"
          options={MASKS}
          value={maskSource}
          onChange={onSwitchMask}
          disabled={busy}
        />
        <p className="control-note">
          {maskSource === "expert"
            ? "Manual segmentation from the BraTS 2021 release."
            : `Predicted by SwinUNETR in ${predMetrics?.seconds ?? "–"} s on the server.`}
        </p>
      </section>

      <section className="control">
        <h2 className="control-title">Region volumes</h2>
        <CompositionBar volumes={maskSource === "model" && model ? model : expert} />
        <table className="region-table">
          <thead>
            <tr>
              <th scope="col">Region</th>
              <th scope="col" className={cell("expert")}>Expert</th>
              {model && <th scope="col" className={cell("model")}>SwinUNETR</th>}
            </tr>
          </thead>
          <tbody>
            {REGIONS.map((r) => (
              <tr key={r.key}>
                <th scope="row">
                  <span className="region-name">
                    <span className={`dot dot-${r.key}`} />
                    {r.name} <span className="muted">{r.code}</span>
                  </span>
                </th>
                <td className={cell("expert")}>{expert[r.key].toFixed(1)}</td>
                {model && <td className={cell("model")}>{model[r.key].toFixed(1)}</td>}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row">Total</th>
              <td className={cell("expert")}>{expert.total.toFixed(1)}</td>
              {model && <td className={cell("model")}>{model.total.toFixed(1)}</td>}
            </tr>
          </tfoot>
        </table>
        <p className="control-note">Volumes in cm³.</p>
      </section>

      {!model && (
        <section className="control">
          <button className="btn btn-primary btn-block" onClick={onRunSegmentation} disabled={busy}>
            {segState === "running" && <span className="spinner spinner-sm" />}
            {segState === "running" ? "Segmenting…" : "Run SwinUNETR segmentation"}
          </button>
          <p className="control-note">
            Runs on the server and can take several minutes. The mask is kept for this case until
            the server restarts.
          </p>
        </section>
      )}
    </aside>
  );
}

import type { RegionVolumes, SegmentationResult } from "../../lib/api/caseViewer";
import type { MaskSource } from "../../lib/niivueCase";
import type { SegState } from "../../lib/useCaseViewer";
import { Segmented } from "../Segmented";
import { REGIONS } from "../../lib/regions";
import { CompositionBar } from "./CompositionBar";

const MASKS: { value: MaskSource; label: string }[] = [
  { value: "expert", label: "Expert" },
  { value: "predicted", label: "SwinUNETR" },
];

interface RegionVolumePanelProps {
  expert: RegionVolumes;
  maskSource: MaskSource;
  segState: SegState;
  maskBusy: boolean;
  predictedMetrics: SegmentationResult | null;
  onSwitchMask: (source: MaskSource) => void;
  onRunSegmentation: () => void;
}

/** Mask switch, region volumes of both masks side by side, and the segmentation trigger. */
export function RegionVolumePanel({
  expert,
  maskSource,
  segState,
  maskBusy,
  predictedMetrics: predicted,
  onSwitchMask,
  onRunSegmentation,
}: RegionVolumePanelProps) {
  const busy = maskBusy || segState === "running";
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
            : `Predicted by SwinUNETR in ${predicted?.seconds ?? "–"} s on the server.`}
        </p>
      </section>

      <section className="control">
        <h2 className="control-title">Region volumes</h2>
        <CompositionBar volumes={maskSource === "predicted" && predicted ? predicted : expert} />
        <table className="region-table">
          <thead>
            <tr>
              <th scope="col">Region</th>
              <th scope="col" className={cell("expert")}>Expert</th>
              {predicted && <th scope="col" className={cell("predicted")}>SwinUNETR</th>}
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
                <td className={cell("expert")}>{expert.volumes_cm3[r.code].toFixed(1)}</td>
                {predicted && (
                  <td className={cell("predicted")}>{predicted.volumes_cm3[r.code].toFixed(1)}</td>
                )}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row">Total</th>
              <td className={cell("expert")}>{expert.total_cm3.toFixed(1)}</td>
              {predicted && <td className={cell("predicted")}>{predicted.total_cm3.toFixed(1)}</td>}
            </tr>
          </tfoot>
        </table>
        <p className="control-note">Volumes in cm³.</p>
      </section>

      {!predicted && (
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

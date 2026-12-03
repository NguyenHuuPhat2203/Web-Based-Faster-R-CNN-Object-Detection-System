import type { Niivue } from "@niivue/niivue";
import { getCaseViewerVolume } from "./api/caseViewer";

export type MaskSource = "expert" | "model";

// BraTS labels 1=NCR, 2=ED, 4=ET: discrete label colormap for NiiVue
const SEG_CMAP = {
  R: [0, 230, 60, 230],
  G: [0, 180, 230, 60],
  B: [0, 60, 60, 60],
  A: [0, 255, 255, 255],
  I: [0, 1, 2, 4],
  labels: ["bg", "NCR", "ED", "ET"],
};

/** Load the T1-CE base plus the chosen mask. Volumes are fetched with the Bearer token and handed to NiiVue as blob URLs. */
export async function loadCaseVolumes(nv: Niivue, caseId: string, mask: MaskSource): Promise<void> {
  const [baseBlob, maskBlob] = await Promise.all([
    getCaseViewerVolume(caseId, "t1ce"),
    getCaseViewerVolume(caseId, mask === "expert" ? "seg" : "pred"),
  ]);
  const urls = [URL.createObjectURL(baseBlob), URL.createObjectURL(maskBlob)];
  try {
    await nv.loadVolumes([
      { url: urls[0], name: "t1ce.nii.gz" },
      // The model mask is served uncompressed, the expert mask gzipped; NiiVue keys on the name.
      { url: urls[1], name: mask === "expert" ? "seg.nii.gz" : "seg.nii" },
    ]);
  } finally {
    urls.forEach((url) => URL.revokeObjectURL(url));
  }
  const seg = nv.volumes[1];
  if (seg) {
    seg.setColormapLabel(SEG_CMAP);
    seg.opacity = 0.9;
  }
}

export function applyView(nv: Niivue, view3d: boolean): void {
  nv.setSliceType(view3d ? nv.sliceTypeRender : nv.sliceTypeMultiplanar);
  if (view3d) nv.setRenderAzimuthElevation(45, 20);
  nv.drawScene();
}

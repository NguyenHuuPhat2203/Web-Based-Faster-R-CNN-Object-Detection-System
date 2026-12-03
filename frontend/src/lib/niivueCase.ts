import type { Niivue } from "@niivue/niivue";
import { getCaseViewerVolume } from "./api/caseViewer";

export type MaskSource = "expert" | "predicted";

// BraTS labels 1=NCR, 2=ED, 4=ET as a discrete NiiVue colormap, in the app's region
// colours (--ncr #ff5d4f, --ed #2ec4a5, --et #f6e016).
const SEG_CMAP = {
  R: [0, 255, 46, 246],
  G: [0, 93, 196, 224],
  B: [0, 79, 165, 22],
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
      // The predicted mask is served uncompressed, the expert mask gzipped; NiiVue keys on the name.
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

/** Opacity of the T1-CE volume in 3D: low enough to see the mask inside the brain. */
const RENDER_BASE_OPACITY = 0.35;

export function applyView(nv: Niivue, view3d: boolean): void {
  nv.setSliceType(view3d ? nv.sliceTypeRender : nv.sliceTypeMultiplanar);
  if (view3d) nv.setRenderAzimuthElevation(45, 20);
  const base = nv.volumes[0];
  if (base) {
    // Slices keep the full-contrast scan; the 3D render shows the tumor through the brain.
    base.opacity = view3d ? RENDER_BASE_OPACITY : 1;
    nv.updateGLVolume();
  }
  nv.drawScene();
}

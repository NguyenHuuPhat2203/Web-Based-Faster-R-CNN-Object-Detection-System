/** BraTS region codes; the API keys region volumes by them (see `ml.core.labels`). */
export type RegionCode = "NCR" | "ED" | "ET";

/** BraTS tumor regions, tumor core first; `key` also names the region's colour class. */
export const REGIONS: { key: "et" | "ncr" | "ed"; name: string; code: RegionCode }[] = [
  { key: "et", name: "Enhancing tumor", code: "ET" },
  { key: "ncr", name: "Necrotic core", code: "NCR" },
  { key: "ed", name: "Edema", code: "ED" },
];

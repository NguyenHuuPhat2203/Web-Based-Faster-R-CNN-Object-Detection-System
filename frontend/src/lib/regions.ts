/** BraTS tumor regions, tumor core first; `key` also names the region's colour class. */
export const REGIONS: { key: "et" | "ncr" | "ed"; name: string; code: string }[] = [
  { key: "et", name: "Enhancing tumor", code: "ET" },
  { key: "ncr", name: "Necrotic core", code: "NCR" },
  { key: "ed", name: "Edema", code: "ED" },
];

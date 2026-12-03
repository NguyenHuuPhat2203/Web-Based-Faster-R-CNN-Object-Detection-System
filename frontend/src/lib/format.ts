/* Display formats shared by every screen, so a value reads the same everywhere. */

/** Server image id as the scan number printed on screens and reports. */
export function scanNumber(id: number): string {
  return `IMG-${String(id).padStart(6, "0")}`;
}

/** Model score in [0, 1] as a percentage with one decimal. */
export function percent(score: number): string {
  return `${(score * 100).toFixed(1)}%`;
}

export function scanDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** "1 scan", "3 scans". */
export function count(n: number, noun: string): string {
  return `${n} ${noun}${n === 1 ? "" : "s"}`;
}

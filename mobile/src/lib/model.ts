export type XY = [number, number];
export type Piece = {
  set_id: number;
  piece_id: string;
  vertices?: XY[];
  center?: XY;
};
export type Progress = {
  revision: number;
  completed: number[];
  issue: string;
  issueAt?: number | null;
};
export type Sheet = Progress & {
  method?: string;
  name: string;
  L: number;
  W: number;
  n: number;
  gap: number;
  minGap: number | null;
  util: number;
  created: number;
  expires: number;
  radii: Record<string, number>;
  placements: Piece[];
};
export type Snapshot = { ticket: string; sheet: Sheet; pending: boolean };
// An untouched practice copy can follow the latest bundled geometry. Never
// migrate a real ticket, a draft report, or work tied to the old coordinates.
export function keepSnapshot(cached: Snapshot | null) {
  if (!cached) return false;
  const { ticket, pending, sheet } = cached;
  return !!(
    ticket ||
    pending ||
    sheet.created ||
    sheet.completed.length ||
    sheet.issue ||
    sheet.issueAt != null
  );
}
export const idsOf = (s: Sheet) =>
  [...new Set(s.placements.map((p) => p.set_id))].sort((a, b) => a - b);
export const number = (n: number, d = 0) =>
  n.toLocaleString("vi-VN", {
    maximumFractionDigits: d,
    minimumFractionDigits: d,
  });
export const wasteM2 = (sheet: Pick<Sheet, "L" | "W" | "util">) =>
  Math.max(0, (sheet.L * sheet.W * (1 - sheet.util)) / 1e6);
export const label = (name: string) =>
  name.replace(/^set_0{3}(\d+)\.json$/, "Mẫu $1").replace(/\.json$/i, "");
export const greeting = (hour: number) => {
  if (hour < 5 || hour >= 18) return "Chào buổi tối";
  if (hour < 11) return "Chào buổi sáng";
  if (hour < 14) return "Chào buổi trưa";
  return "Chào buổi chiều";
};
export const code = (n: number) => String(n).padStart(2, "0");
export function tokenOf(input: string) {
  const value = input.trim();
  if (/^[a-f0-9]{48}$/.test(value)) return value;
  return (
    value.match(
      /^https?:\/\/[^/?#\s]+\/mobile\/#ticket=([a-f0-9]{48})$/,
    )?.[1] ?? ""
  );
}
export function nextProgress(s: Sheet, id: number): Progress {
  if (!s.placements.some((p) => p.set_id === id))
    throw Error("Bộ này không có trên phiếu.");
  const list = s.completed.includes(id)
    ? s.completed.filter((k) => k !== id)
    : [...s.completed, id].sort((a, b) => a - b);
  return {
    revision: s.revision,
    completed: list,
    issue: s.issue,
    issueAt: s.issueAt ?? null,
  };
}
export function contains(
  piece: Piece,
  radii: Sheet["radii"],
  x: number,
  y: number,
) {
  if (piece.center)
    return (
      Math.hypot(x - piece.center[0], y - piece.center[1]) <=
      radii[piece.piece_id]
    );
  const v = piece.vertices!;
  let inside = false;
  for (let i = 0, j = v.length - 1; i < v.length; j = i++) {
    const [a, b] = v[i],
      [c, d] = v[j];
    if (b > y !== d > y && x < ((c - a) * (y - b)) / (d - b) + a)
      inside = !inside;
  }
  return inside;
}
// Return the piece centre in the same normalized coordinates used for hits.
export function spot(sheet: Sheet, at: number, rotated: boolean) {
  const p = sheet.placements[at];
  if (!p) return null;
  const points = p.vertices ?? (p.center ? [p.center] : []);
  if (!points.length) return null;
  let x0 = Infinity,
    y0 = Infinity,
    x1 = -Infinity,
    y1 = -Infinity;
  for (const [x, y] of points) {
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    y0 = Math.min(y0, y);
    y1 = Math.max(y1, y);
  }
  const u = (x0 + x1) / (2 * sheet.L),
    v = (y0 + y1) / (2 * sheet.W);
  return rotated ? { x: v, y: u } : { x: u, y: 1 - v };
}
// Clockwise portrait view maps the mathematical origin to the top left.
export function hit(sheet: Sheet, x: number, y: number, rotated: boolean) {
  const u = rotated ? y * sheet.L : x * sheet.L,
    v = rotated ? x * sheet.W : (1 - y) * sheet.W;
  return sheet.placements.find((p) => contains(p, sheet.radii, u, v));
}

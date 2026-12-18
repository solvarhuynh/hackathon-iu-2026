export type XY = [number, number];
export type Piece = {
  id: string;
  quantity: number;
  radius?: number;
  vertices?: XY[];
};
export type Input = { L: number; W: number; pieces: Piece[] };
export type Placement = {
  piece_id: string;
  set_id: number;
  vertices?: XY[];
  center?: XY;
};
export type Report = {
  n: number;
  WA: number;
  valid: boolean;
  util: number;
  minGap: number | null;
  closest: number[];
  errors: { message: string; indices: number[] }[];
  errorCount: number;
};
export type Variant = Report & {
  mode: number;
  title: string;
  improved: boolean;
  elapsed: number;
  seconds: number;
  used: number;
  pairs: number;
  filled: number;
  repairs: number;
  limited: boolean;
  aborted: boolean;
};
export type Quality = "quick" | "auto" | "deep" | "viewer";
export type Config = { quality: Quality; seconds: number; gap: number };
export type Ticket = Config & {
  id: string;
  contest?: boolean;
  name: string;
  created: number;
  status: "running" | "done" | "failed" | "stopped" | "interrupted";
  elapsed: number;
  lockCount: number;
};
export type Job = Ticket & {
  data: Input;
  choice: { ai: boolean; order: number[]; modes?: number[]; gain: number[] };
  best: number;
  m: number;
  area: number | null;
  bound: number;
  results: Variant[];
  phase: { title: string; index: number; total: number };
  error?: string;
  skipped: { title: string; reason: string }[];
};
export type RecordRow = Ticket & { result: Variant | null };
export type Info = {
  samples: string[];
  modes: string[];
  hosted?: boolean;
  mobile?: boolean;
  sprint?: boolean;
  mixed?: boolean;
  contest?: {
    count: number;
    sets: number;
    meanUtil: number;
    waste: number;
  } | null;
  training?: {
    ai: number;
    top1: number;
    train: number;
    holdout: number;
    single: number[];
    best3: number;
    trainBest: number;
    features: number;
    wins: number;
    losses: number;
  };
  evaluation?: {
    count: number;
    sets: number;
    totalWA: number;
    meanUtil: number;
    comparison?: {
      previousMeanUtil: number;
      savedWA: number;
      extraSets: number;
      improved: number;
      equal: number;
      regressed: number;
    };
    valid: number;
    better: number;
    worse: number;
    maxSeconds: number;
  };
};
// Keep labels consistent for saved runs and new jobs, including the step size.
const strategyNames = new Map([
  ["Hộp bao", "Xếp theo khung"],
  ["Cân bằng biên", "Căn đều mép"],
  ["Căn theo dải", "Xếp theo hàng"],
  ["Căn dải theo biên cong", "Theo đường cong"],
  ["Ép biên cong", "Ghép sát đường cong"],
  ["Nén và xoay đồng thời", "Xoay và xếp sát"],
  ["Dời mảnh và xếp lại", "Dời mảnh"],
  ["Đọc hình học", "Đang đọc mẫu"],
]);
export function strategyLabel(title = "") {
  const [name, ...details] = title.split(" · ");
  return [strategyNames.get(name) ?? name, ...details].join(" · ");
}

export const qualities = {
  quick: "Nhanh",
  auto: "Cân bằng",
  deep: "Chuyên sâu",
  viewer: "Demo IU",
};
export const state = {
  running: "Đang xếp",
  done: "Hoàn tất",
  failed: "Lỗi",
  stopped: "Đã dừng",
  interrupted: "Gián đoạn",
};
export const colors = [
  "#d06566",
  "#f58a39",
  "#205195",
  "#58b8b4",
  "#2589c4",
  "#788fd7",
  "#2c9fc9",
  "#e4766a",
  "#5575b5",
  "#e5b04f",
  "#629da8",
  "#3d69a3",
  "#a079c3",
  "#6da784",
  "#c55260",
  "#9c8a75",
];
const pigment = (i: number) => colors[i % colors.length] || "#778799";
export const hue = (i: number) =>
  `var(--piece-${i % colors.length}, ${pigment(i)})`;
export const fmt = (n: number, places = 0) =>
  n.toLocaleString("vi-VN", {
    minimumFractionDigits: places,
    maximumFractionDigits: places,
  });
export const pc = (n: number) => fmt(n * 100, 2) + "%";
export const pieceLabel = (id: string) => {
  if (id.length <= 24) return id;
  const chars = Array.from(id);
  return chars.length <= 24
    ? id
    : chars.slice(0, 12).join("") + "…" + chars.slice(-8).join("");
};
export const areaLabel = (n: number | null, places = 0) => {
  if (n === null || !Number.isFinite(n)) return "Vượt phạm vi hiển thị";
  return (
    (n >= 1e12 ? n.toExponential(3).replace(".", ",") : fmt(n, places)) + " mm²"
  );
};
export const date = (n: number) =>
  new Date(n * 1000).toLocaleString("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
export const errorText = (err: unknown) =>
  err instanceof Error ? err.message : "Lỗi kết nối máy chủ";
export const area = (p: Piece) =>
  p.radius
    ? Math.PI * p.radius ** 2
    : Math.abs(
        p.vertices!.reduce(
          (a, [x, y], i, v) =>
            a + x * v[(i + 1) % v.length][1] - y * v[(i + 1) % v.length][0],
          0,
        ),
      ) / 2;
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}
export async function api<T>(
  path: string,
  body?: unknown,
  method?: string,
): Promise<T> {
  const r = await fetch("/api/" + path, {
    method: method ?? (body ? "POST" : "GET"),
    body: body ? JSON.stringify(body) : undefined,
    headers: { "Content-Type": "application/json" },
    signal: AbortSignal.timeout(45000),
  });
  if (!r.headers.get("content-type")?.includes("application/json"))
    throw new ApiError(r.status, "Máy chủ đang bận. Vui lòng thử lại.");
  const result = await r.json();
  if (!r.ok)
    throw new ApiError(
      r.status,
      typeof result.detail === "string"
        ? result.detail
        : "Dữ liệu không hợp lệ. Kiểm tra cấu hình và định dạng JSON.",
    );
  return result;
}
export async function readFileText(f: File) {
  if (f.size > 48 * 1024 * 1024) throw Error("Tệp vượt quá 48 MB.");
  return (await f.text()).replace(/^\uFEFF/, "");
}
export async function readFile(f: File) {
  const text = await readFileText(f);
  try {
    return JSON.parse(text);
  } catch {
    throw Error("Không đọc được JSON. Hãy kiểm tra tệp.");
  }
}
export const link = (job: Job, i: number) =>
  "/api/jobs/" + job.id + "/result/" + i;
export function download(
  name: string,
  data: string,
  type = "application/json",
) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}

// Coordinates stay in millimetres, with a positive Y axis in the solver.
// Only the outer SVG group flips the display axis.
export function vectorFile(data: Input, plan: Placement[]) {
  const ids = new Map(data.pieces.map((p, i) => [p.id, { i, r: p.radius }]));
  const parts = plan.map((p) => {
    const piece = ids.get(p.piece_id)!;
    const attrs =
      ' data-set="' +
      p.set_id +
      '" data-type="' +
      piece.i +
      '" fill="' +
      pigment(piece.i) +
      '"';
    return p.center
      ? '<circle cx="' +
          p.center[0] +
          '" cy="' +
          p.center[1] +
          '" r="' +
          piece.r +
          '"' +
          attrs +
          "/>"
      : '<polygon points="' + p.vertices!.join(" ") + '"' + attrs + "/>";
  });
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" width="' +
    data.L +
    'mm" height="' +
    data.W +
    'mm" viewBox="0 0 ' +
    data.L +
    " " +
    data.W +
    '"><title>SeamNest · ShipCODE</title><g transform="translate(0 ' +
    data.W +
    ') scale(1 -1)">' +
    parts.join("") +
    "</g></svg>"
  );
}

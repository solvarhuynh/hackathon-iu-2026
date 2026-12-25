// Tính đường nối và lộ trình của chấm chạy cho từng mục, từ danh sách khối đang hiện.
import { COL, NODES, ROW, STEPS, isNew, stateAt } from "./data.ts";

export type Pt = [number, number];
export type Edge = { id: string; from: string; to: string; pts: Pt[]; outer: boolean; label?: { text: string; at: Pt } };
/** `routes` lặp quanh phần lõi, `tour` là chấm chính đi trọn hệ thống. */
export type Graph = { edges: Map<string, Edge>; routes: Edge[][]; tour: Edge[] };

export const HALF_W = 1.15;
export const HALF_D = 0.5;
export const GATE_D = 0.82;
const BY_ID = new Map(NODES.map((n) => [n.id, n]));
const JOIN = 2.6 * ROW; // Hai cánh nhập lại vào cột giữa ở độ sâu này.
const BYPASS = 1.5;

export function graph(step: number): Graph {
  const has = (id: string) => stateAt(BY_ID.get(id)!, step) !== null;
  const edges = new Map<string, Edge>();
  const at = (id: string) => BY_ID.get(id)!;
  const depth = (id: string) => (at(id).kind === "gate" ? GATE_D : HALF_D);
  const top = (id: string): Pt => [at(id).x, at(id).z - depth(id)];
  const bottom = (id: string): Pt => [at(id).x, at(id).z + depth(id)];
  // Góc hình thoi được bo tròn nên đường nối bắt đầu sâu hơn một chút.
  const side = (id: string) => HALF_W - (at(id).kind === "gate" ? 0.1 : 0);
  const left = (id: string): Pt => [at(id).x - side(id), at(id).z];
  const right = (id: string): Pt => [at(id).x + side(id), at(id).z];
  const link = (from: string, to: string, pts: Pt[], label?: Edge["label"]) => {
    const outer = !!(at(from).outer || at(to).outer);
    edges.set(`${from}>${to}`, { id: `${from}>${to}`, from, to, pts, outer, label });
  };
  const down = (from: string, to: string, label?: Edge["label"]) => link(from, to, [bottom(from), top(to)], label);

  const first = has("init") ? "init" : "place";
  down("start", "data");
  down("data", first);
  if (first === "init") down("init", "place");
  down("place", "valid");
  down("valid", "keep", { text: "Có", at: [0.4, 4.98 * ROW] });

  const last = has("time") ? "time" : "keep";
  const yes = has("time") ? { text: "Có", at: [0.4, 8.92 * ROW] as Pt } : undefined;
  const split = 9.45 * ROW;
  link(last, "file", [bottom(last), [0, split], [-COL, split], top("file")], yes);
  link(last, "ticket", [bottom(last), top("ticket")]);
  link("ticket", "phone", [right("ticket"), left("phone")], { text: "QR", at: [COL / 2, 10.3 * ROW] });
  down("phone", "view");
  down("view", "done");
  link("done", "track", [left("done"), right("track")]);
  down("track", "end");
  link("file", "end", [bottom("file"), [-COL, at("end").z], left("end")]);

  const drafts = ["alns", "beam", "draft", "cols", "mixed"].filter(has);
  if (has("time")) {
    down("keep", "time");
    link("valid", "time", [right("valid"), [BYPASS, at("valid").z], [BYPASS, 6.72 * ROW], [0, 6.72 * ROW], top("time")], {
      text: "Không",
      at: [BYPASS + 0.46, 5.3 * ROW],
    });
    const no = { text: "Không", at: [-1.2, 7.8 * ROW - 0.5] as Pt };
    link("time", "redo", [left("time"), right("redo")], no);
    if (!drafts.length) link("redo", "place", [top("redo"), [-COL, at("place").z], left("place")]);
  }

  // Cánh trái: các cách dựng nháp, rồi nén, rồi nhập lại vào bước kiểm tra.
  const press = ["rank", "press", "move"].filter(has);
  for (const id of drafts) {
    const bus = -2 * COL - HALF_W - 0.42;
    link("redo", id, [left("redo"), [bus, at("redo").z], [bus, at(id).z], left(id)]);
    link(id, press[0], [right(id), [-1.5 * COL, at(id).z], [-1.5 * COL, at(press[0]).z], left(press[0])]);
  }
  press.slice(1).forEach((id, i) => down(press[i], id));
  const lastPress = press.at(-1);
  if (lastPress === "move") link("move", "valid", [right("move"), [0, JOIN], top("valid")]);
  else if (lastPress) link(lastPress, "valid", [bottom(lastPress), [-COL, JOIN], [0, JOIN], top("valid")]);

  // Cánh phải: ghép làn.
  const lanes = ["fork", "lanes", "tie", "stack", "floor", "tune", "build", "patch", "fix"].filter(has);
  if (lanes.length) {
    link("time", "fork", [right("time"), left("fork")], { text: "Không", at: [1.2, 7.8 * ROW - 0.5] });
    link("fork", "lanes", [right("fork"), left("lanes")]);
    const tail = lanes.slice(lanes.indexOf("build"));
    const up = lanes.slice(1, -tail.length);
    up.slice(1).forEach((id, i) => link(up[i], id, [top(up[i]), bottom(id)]));
    const end = up.at(-1)!;
    link(end, "build", end === "tune" ? [left("tune"), right("build")] : [top(end), [2 * COL, at("build").z], right("build")]);
    tail.slice(1).forEach((id, i) => down(tail[i], id));
    link("fix", "valid", [left("fix"), [0, JOIN], top("valid")]);
  }

  const walk = (ids: string[]) =>
    ids.slice(1).map((id, i) => {
      const edge = edges.get(`${ids[i]}>${id}`);
      if (!edge) throw Error(`Thiếu đường nối ${ids[i]} > ${id} ở mục ${step}`);
      return edge;
    });

  const routes: Edge[][] = [];
  let tour: Edge[];
  const out = [last, "ticket", "phone", "view", "done", "track", "end"];
  const intro = ["start", "data", ...(first === "init" ? ["init"] : []), "place", "valid", "keep"];
  const exit = out.slice(0, 2);
  if (!has("time")) {
    tour = walk([...intro, ...out.slice(1)]);
    routes.push(walk([...intro.slice(1), "ticket"]));
  } else {
    // Khối vừa thêm được chạy trước, rồi tới hai cách dựng nháp khác.
    const fresh = drafts.filter((id) => isNew(at(id), step));
    const order = [...fresh, ...drafts.filter((id) => !fresh.includes(id)).reverse()].slice(0, 3);
    const laps = (drafts.length ? order : ["place"]).map((id, i) => {
      const body = id === "place" ? ["place"] : [id, ...press];
      return ["time", "redo", ...body, "valid", ...(i % 2 ? [] : ["keep"]), "time"];
    });
    const loops = laps.flatMap(walk);
    tour = [...loops, ...walk(out), ...walk([...intro, "time"])];
    routes.push([...loops, ...walk(exit), ...walk([...intro.slice(1), "time"])]);
  }
  if (lanes.length) {
    const lap = ["time", ...lanes, "valid", "keep", "time"];
    routes.push(walk(lap));
  }
  return { edges, routes, tour };
}

/** Khung cần nhìn thấy: phần lõi của mục đó. */
export function frame(step: number) {
  const core = NODES.filter((n) => !n.outer && stateAt(n, step));
  const xs = core.map((n) => n.x);
  const zs = core.map((n) => n.z);
  const pad = Math.max(...xs) - Math.min(...xs) > 8 ? 1.7 : 1.3;
  return {
    x0: Math.min(...xs, -1.6) - pad,
    x1: Math.max(...xs, 1.6) + pad,
    z0: Math.min(...zs, -0.6) - 1.75,
    z1: Math.max(...zs, 7.2) + 1.15,
  };
}

/** Luồng của mục dưới dạng chữ, cho trình đọc màn hình và máy không có WebGL. */
export function outline(step: number) {
  return NODES.filter((n) => !n.outer && stateAt(n, step)).map((n) => {
    const state = stateAt(n, step)!;
    return { label: state.label, hint: state.hint, fresh: isNew(n, step) };
  });
}

// Báo lỗi ngay khi dựng nếu một mục có lộ trình đứt.
export const GRAPHS = STEPS.map((_, i) => graph(i));

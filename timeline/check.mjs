// Tính lại số bộ, % vải dùng và vải thừa của từng mục từ CSV gốc trong repo.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { NODES, STEPS, stateAt } from "./src/data.ts";

const root = fileURLToPath(new URL("..", import.meta.url));
const SHEET = 9e6;
const read = ({ csv, ref }) =>
  ref
    ? execFileSync("git", ["-C", root, "show", `${ref}:${csv}`], { encoding: "utf8", maxBuffer: 1 << 26 })
    : readFileSync(root + csv, "utf8");
const cache = new Map();
function rows(source) {
  const key = `${source.ref}:${source.csv}`;
  if (!cache.has(key)) {
    // Các bảng này không có dấu phẩy hay xuống dòng bên trong ô ở những cột cần dùng.
    const [head, ...lines] = read(source).replace(/^\uFEFF/, "").trim().split(/\r?\n/);
    const names = head.split(",");
    cache.set(key, lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [names[i], v]))));
  }
  return cache.get(key);
}
const area = new Map(rows({ csv: "models/benchmarks/baseline.csv" }).map((r) => [r.file, Number(r.area)]));
function measure(source) {
  const used = rows(source).filter((r) => area.has(r.file));
  if (used.length !== 200) throw Error(`${source.csv}: có ${used.length} tấm, cần 200`);
  let kits = 0;
  let cloth = 0;
  for (const r of used) {
    kits += Number(r[source.n]);
    cloth += Number(r[source.n]) * area.get(r.file);
  }
  return { kits, util: (100 * cloth) / (200 * SHEET), waste: (200 * SHEET - cloth) / 1e6 };
}

const problems = [];
const same = (label, shown, real, tol) => {
  if (!(Math.abs(shown - real) <= tol)) problems.push(`${label}: đang ghi ${shown}, CSV cho ${real}`);
};
STEPS.forEach((step, i) => {
  const real = measure(step.source);
  const name = `${i}. ${step.name}`;
  same(`${name}, số bộ`, step.kits, real.kits, 0);
  same(`${name}, %`, step.util, real.util, 0.00501);
  same(`${name}, m² thừa`, step.waste, real.waste, 0.00501);
  if (step.base) {
    const base = measure(step.base.source);
    same(`${name}, số bộ của mốc so`, step.base.kits, base.kits, 0);
    same(`${name}, % của mốc so`, step.base.util, base.util, 0.00501);
  }
  if (i && !NODES.some((n) => n.states.some((x) => x.at === i && x.label)))
    problems.push(`${name}: chưa có khối nào thay đổi trong sơ đồ`);
});
for (const n of NODES)
  if (!STEPS.some((_, i) => stateAt(n, i))) problems.push(`khối ${n.id} không xuất hiện ở mục nào`);

// Mỗi hướng tìm ra bao nhiêu bộ. Chế độ 40 trong nhật ký là hướng 2.
const logs = new Map();
STEPS.forEach((step, i) => {
  if (!step.race) return;
  const { ground, one, two, log, ver } = step.race;
  if (!logs.has(log)) logs.set(log, readFileSync(root + log, "utf8").trim().split(/\r?\n/).map((l) => JSON.parse(l)));
  const used = new Map(logs.get(log).filter((r) => area.has(r.file) && (!ver || r.ver === ver)).map((r) => [r.file, r]));
  const split = (r) => {
    let had = 0;
    const sum = [0, 0];
    for (const [, n, mode] of r.gains) {
      sum[mode === 40 ? 1 : 0] += n - had;
      had = n;
    }
    return sum;
  };
  const name = `${i}. ${step.name}`;
  same(`${name}, số bộ hướng 1 trên tấm mẫu`, ground, split(used.get("set_000573"))[0], 0);
  if (one === undefined) return;
  same(`${name}, số tấm trong nhật ký`, 200, used.size, 0);
  const total = [...used.values()].map(split).reduce((a, b) => [a[0] + b[0], a[1] + b[1]], [0, 0]);
  same(`${name}, hướng 1`, one, total[0], 0);
  same(`${name}, hướng 2`, two, total[1], 0);
  same(`${name}, tổng hai hướng`, one + two, step.kits, 0);
});

// Trên tấm mẫu, sơ đồ mô phỏng của mỗi mục phải có đúng số bộ mà CSV của mục đó ghi.
const { name: sample, sims } = JSON.parse(readFileSync(new URL("src/sheets.json", import.meta.url), "utf8"));
STEPS.forEach((step, i) => {
  const key = step.branch ? "branch" : Math.max(...Object.keys(sims).map(Number).filter((k) => k <= i));
  const row = rows(step.source).find((r) => r.file === `set_000${sample}`);
  same(`${step.name}, số bộ trên tấm mẫu (sơ đồ ${key})`, sims[key].kits, Number(row[step.source.n]), 0);
});

if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log(`Khớp: ${STEPS.length} mục, mỗi mục 200 tấm.`);

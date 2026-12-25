import "@fontsource-variable/inter";
import "./style.css";
import { LATEST, NODES, STEPS, stateAt } from "./data.ts";
import { outline } from "./graph.ts";
import { Stage, actOf, type Beat } from "./scene.ts";
import { SHEET_NAME, Sheet, groundOf, simOf } from "./sheet.ts";

const num = (v: number, digits = 2) => v.toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  return node;
};

const story = document.querySelector<HTMLElement>(".story")!;
const days = document.querySelector<HTMLElement>(".days")!;
const view = document.querySelector<HTMLElement>("#view")!;
const now = document.querySelector<HTMLElement>("#now")!;
const run = document.querySelector<HTMLButtonElement>("#run")!;

const hero = el("section", "step hero");
hero.dataset.step = String(LATEST);
hero.dataset.overview = "1";
const latest = STEPS[LATEST];
hero.append(
  el("h1", "", `Xếp kín ${num(latest.util)}% tấm vải`),
  el("p", "text", `Bản đầu chỉ dùng được ${num(STEPS[0].util)}%. Lướt xuống để xem mỗi thí nghiệm thêm gì vào bộ giải. Khối xanh là phần vừa thêm hoặc vừa đổi. Tấm vải bên dưới xếp theo khối đang sáng.`),
  el("p", "text", "Hiện có hai hướng chạy cùng lúc. Hướng 1 dựng nháp rồi nén, hướng 2 ghép làn. Hướng nào thêm được bộ trước thì giữ sơ đồ của hướng đó."),
  el("p", "meta", "Đo trên cùng 200 tấm vải công khai, mỗi tấm 6 × 1,5 m. Sơ đồ trên tấm mẫu là kết quả thật của bộ giải, còn thứ tự đặt và bước ép chỉ là mô phỏng."),
);
story.append(hero);

const seen = new Set<string>();
STEPS.forEach((step, i) => {
  const box = el("section", step.branch ? "step branch" : "step");
  box.id = `b${i}`;
  box.dataset.step = String(i);
  const day = step.date.slice(0, 5);

  const when = el("p", "when");
  const time = el("time", "", step.date);
  time.dateTime = step.date.split("/").reverse().join("-");
  when.append(time, ` do ${step.by} làm`);
  if (step.branch) when.append(el("span", "flag", "Nhánh riêng"));
  else if (i === LATEST) when.append(el("span", "flag", "Mới nhất"));

  const base = step.base ?? STEPS[i - 1];
  const gain = el("p", "gain");
  if (base) {
    gain.append(el("strong", "", `Tăng ${num(step.util - base.util)} điểm`), `, thêm ${num(step.kits - base.kits, 0)} bộ`);
    if (step.branch) gain.append(" so với bản một chiều đầu tiên");
  } else gain.append("Mốc xuất phát");

  const facts = el("dl", "facts");
  const fact = (name: string, value: string) => {
    const row = el("div");
    row.append(el("dt", "", name), el("dd", "", value));
    facts.append(row);
  };
  fact("Số bộ xếp được", num(step.kits, 0));
  if (step.race?.one) {
    fact("Hướng 1 tìm ra", num(step.race.one, 0));
    fact("Hướng 2 tìm thêm", num(step.race.two!, 0));
  }
  fact("Vải thừa", `${num(step.waste, 1)} m²`);
  if (step.seconds) fact("Thời gian mỗi tấm", `${step.seconds} giây`);

  const list = el("ol", "flow");
  for (const b of outline(i)) list.append(el("li", "", `${b.label}. ${b.hint}${b.fresh ? " (mới)" : ""}`));

  box.append(when, el("h2", "", step.name), el("p", "util", `${num(step.util)}%`), gain, el("p", "text", step.text), facts);
  if (step.note) box.append(el("p", "meta", step.note));
  box.append(list);
  story.append(box);

  if (!seen.has(day)) {
    seen.add(day);
    const link = el("a", "", day);
    link.href = `#b${i}`;
    link.dataset.day = day;
    days.append(link);
  }
});

const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
let stage: Stage | null = null;
let sheet: Sheet | null = null;
const clothN = document.querySelector<HTMLElement>("#cloth-n")!;
const clothNote = document.querySelector<HTMLElement>("#cloth-note")!;
let shown = LATEST;

let current: HTMLElement | null = null;
/** Khối đang được rê chuột, ưu tiên hơn khối đang chạy. */
let pointed: string | null = null;
let settle = 0;

function mark(section: HTMLElement) {
  if (section === current) return;
  const first = !current;
  current = section;
  const step = Number(section.dataset.step);
  const overview = section.dataset.overview === "1";
  // Lướt nhanh qua nhiều mục thì chỉ dựng lại sơ đồ ở mục dừng lại.
  stage?.halt();
  tell("", "");
  clear();
  clearTimeout(settle);
  settle = setTimeout(
    () => {
      shown = step;
      stage?.show(step, overview);
      lay();
    },
    first ? 0 : 200,
  );
  for (const s of story.children) s.classList.toggle("on", s === section);
  const day = overview ? "" : STEPS[step].date.slice(0, 5);
  for (const a of days.querySelectorAll("a")) {
    if (a.dataset.day === day) {
      a.setAttribute("aria-current", "true");
      if (days.scrollWidth > days.clientWidth) days.scrollLeft = a.offsetLeft - days.offsetLeft - (days.clientWidth - a.offsetWidth) / 2;
    } else a.removeAttribute("aria-current");
  }
}

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
const count = (kits: number, util: number) => `${kits} bộ, dùng ${num(util)}% vải`;

/** Sang mục khác thì tấm vải trắng lại, chờ hướng đang chạy xếp vào. */
function clear() {
  if (!stage?.running) return;
  sheet?.set({ fill: 0, extra: 0, scan: -1, flash: 0 });
  clothN.textContent = "Tấm vải trống";
}

/** Vào một mục: tấm trắng nếu đang chạy, sơ đồ cuối cùng nếu đã dừng. */
function lay() {
  if (!sheet) return;
  const { sim } = simOf(shown);
  sheet.use(sim);
  if (stage!.running) clear();
  else {
    sheet.set({ fill: 1, extra: 0, scan: -1, flash: 0 });
    clothN.textContent = count(sim.kits, sim.util);
  }
  note();
}

function note() {
  const { sim, before, from } = simOf(shown);
  clothNote.textContent = `Tấm mẫu ${SHEET_NAME}`;
  if (current === hero) clothNote.append(", sơ đồ tốt nhất hiện có");
  else if (from !== shown) clothNote.append(", dùng lại sơ đồ", el("span", "wide", ` của bước ${STEPS[from].name}`));
  else if (before) clothNote.append(`, hơn bước trước ${sim.kits - before.kits} bộ`);
}

/** Tấm vải làm đúng việc của khối đang sáng. */
function play({ id, act, t, index, walk, lead }: Beat) {
  if (!pointed) {
    if (act === "lead") tell("Hướng 1 chạy trước", "Vẫn dựng nháp rồi nén, cho ngay một sơ đồ để giữ.");
    else say(id);
  }
  if (!sheet) return;
  const { sim, before } = simOf(shown);
  const ground = lead ? groundOf(shown)! : null;
  const placing = (s: typeof sim, part: number) => `${num(Math.round(part * s.pieces.length), 0)}/${num(s.pieces.length, 0)} mảnh`;
  if (act === "lead") {
    const fill = clamp01(t / 0.8);
    sheet.use(ground!);
    sheet.set({ fill, extra: 0, scan: -1, flash: 0 });
    clothN.textContent = fill < 1 ? `Hướng 1 đang xếp ${placing(ground!, fill)}` : `Hướng 1 giữ ${count(ground!.kits, ground!.util)}`;
    return;
  }
  if (act === "plan") {
    if (walk.slice(lead, index).some((x) => actOf(x) === "build")) return;
    if (ground) clothN.textContent = `Đang giữ ${ground.kits} bộ của hướng 1`;
    else clear();
    return;
  }
  const held = ground ?? before;
  const added = held ? sim.kits - held.kits : 0;
  sheet.use(sim, added ? held!.kits : Infinity);
  // Nháp chỉ dài hơn tấm khi trong lộ trình có bước ép nó về.
  const presses = walk.slice(lead).filter((x) => actOf(x) === "press");
  const long = presses.length ? 0.06 : 0;
  if (act === "build") {
    sheet.set({ fill: t, extra: long, scan: -1, flash: 0 });
    clothN.textContent = `${lead ? "Hướng 2 đang" : "Đang"} xếp ${placing(sim, t)}`;
  } else if (act === "press") {
    const ease = t * t * (3 - 2 * t);
    const left = 1 - (presses.indexOf(id) + ease) / presses.length;
    sheet.set({ fill: 1, extra: long * left, scan: -1, flash: 0 });
    clothN.textContent = `Nháp còn dài hơn tấm ${num(6000 * long * left, 0)} mm`;
  } else if (act === "check") {
    sheet.set({ fill: 1, extra: 0, scan: t < 1 ? t : -1, flash: 0 });
    clothN.textContent = "Đang kiểm tra khe giữa các mảnh";
  } else {
    sheet.set({ fill: 1, extra: 0, scan: -1, flash: added ? clamp01(Math.sin(Math.PI * t) * 3) : 0 });
    clothN.textContent = count(sim.kits, sim.util);
    if (added && t < 1) clothNote.textContent = `Phần màu cam là ${added} bộ ${lead ? "hướng 2 tìm thêm" : "thêm được"}`;
    else if (added) note();
  }
}

function say(id: string | null) {
  const node = NODES.find((n) => n.id === id);
  const state = node && stateAt(node, shown);
  if (state) tell(state.label, state.hint);
}
let told = "";
function tell(title: string, hint: string) {
  if (title + hint === told) return;
  told = title + hint;
  now.replaceChildren(el("strong", "", title), el("span", "", hint));
}

function setRun(on: boolean) {
  if (stage) stage.running = on;
  run.textContent = on ? "Dừng chạy" : "Chạy tiếp";
}

// Chữ trên khối vẽ bằng canvas nên phải có phông trước.
await Promise.all([600, 500].map((w) => document.fonts.load(`${w} 20px "Inter Variable"`, "Xếp rập đủ bộ ữ").catch(() => [])));
try {
  stage = new Stage(view, calm);
  stage.onNode = (id) => {
    pointed = id;
    say(id);
  };
  stage.onBeat = play;
  sheet = new Sheet(document.querySelector<HTMLElement>("#cloth")!);
  setRun(!calm);
  run.addEventListener("click", () => {
    setRun(!stage!.running);
    // Dừng đúng lúc tấm còn trắng thì hiện sơ đồ cuối, không để người xem nhìn tấm trống.
    if (!stage!.running && sheet!.empty) lay();
  });
} catch {
  // Không có WebGL: hiện luồng xử lý dạng chữ ngay trong từng mục.
  document.documentElement.classList.add("plain");
  run.hidden = true;
}

const sections = [...story.children] as HTMLElement[];
const phone = matchMedia("(max-width: 899px)");
let watch: IntersectionObserver | null = null;
function follow() {
  watch?.disconnect();
  watch = new IntersectionObserver(
    // Khi máy bận, các tín hiệu dồn lại và có thể đã cũ. Đo lại vị trí thật.
    () => {
      const line = innerHeight * (phone.matches ? 0.725 : 0.505);
      const hit = sections.find((s) => s.getBoundingClientRect().bottom > line);
      if (hit) mark(hit);
    },
    // Chỉ một vạch mỏng: trên máy tính ở giữa màn hình, trên điện thoại ở nửa dưới.
    { rootMargin: phone.matches ? "-72% 0px -27% 0px" : "-50% 0px -49% 0px" },
  );
  for (const s of sections) watch.observe(s);
}
phone.addEventListener("change", follow);
mark(sections[0]);
// Các mục do mã dựng nên trình duyệt chưa tự nhảy tới link dạng /#b17 được.
document.getElementById(location.hash.slice(1))?.scrollIntoView();
// Cuộn mượt lúc mới mở trang sẽ cộng dồn với cú nhảy trên và trôi quá đích.
for (const type of ["pointerdown", "keydown"])
  addEventListener(type, () => document.documentElement.classList.add("smooth"), { once: true });
follow();

import "@fontsource-variable/inter";
import "./style.css";
import { LATEST, NODES, STEPS, stateAt } from "./data.ts";
import { outline } from "./graph.ts";
import { Stage } from "./scene.ts";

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
  el("p", "text", `Bản đầu chỉ dùng được ${num(STEPS[0].util)}%. Lướt xuống để xem mỗi thí nghiệm thêm gì vào bộ giải. Khối xanh là phần vừa thêm hoặc vừa đổi.`),
  el("p", "meta", "Đo trên cùng 200 tấm vải công khai, mỗi tấm 6 × 1,5 m."),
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
let shown = LATEST;

function mark(section: HTMLElement) {
  shown = Number(section.dataset.step);
  const overview = section.dataset.overview === "1";
  stage?.show(shown, overview);
  for (const s of story.children) s.classList.toggle("on", s === section);
  const day = overview ? "" : STEPS[shown].date.slice(0, 5);
  for (const a of days.querySelectorAll("a")) {
    if (a.dataset.day === day) {
      a.setAttribute("aria-current", "true");
      if (days.scrollWidth > days.clientWidth) days.scrollLeft = a.offsetLeft - days.clientWidth / 2;
    } else a.removeAttribute("aria-current");
  }
}

function say(id: string | null) {
  const node = NODES.find((n) => n.id === id);
  const state = node && stateAt(node, shown);
  if (!state) return;
  now.replaceChildren(el("strong", "", state.label), el("span", "", state.hint));
}

function setRun(on: boolean) {
  if (stage) stage.running = on;
  run.textContent = on ? "Dừng chạy" : "Chạy tiếp";
}

// Chữ trên khối vẽ bằng canvas nên phải có phông trước.
await Promise.all([600, 500].map((w) => document.fonts.load(`${w} 20px "Inter Variable"`, "Xếp rập đủ bộ ữ").catch(() => [])));
try {
  stage = new Stage(view, calm);
  stage.onNode = say;
  setRun(!calm);
  run.addEventListener("click", () => setRun(!stage!.running));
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

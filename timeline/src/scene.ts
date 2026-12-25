import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { NODES, isNew, stateAt, type Kind, type Node } from "./data.ts";
import { GATE_D, GRAPHS, HALF_D, HALF_W, ZONES, frame, type Edge, type Pt } from "./graph.ts";

const WHITE = new THREE.Color("#ffffff");
// Đậm hơn #0071e3 một chút vì ánh sáng làm mặt khối sáng lên.
const BLUE = new THREE.Color("#0060d0");
const RUN = new THREE.Color("#b64400");
const FONT = '"Inter Variable", "Helvetica Neue", Arial, sans-serif';
const HEIGHT = 0.56;
/** Đường nối chạy lơ lửng ngang thân khối. */
const PIPE = 0.32;
const TILT = THREE.MathUtils.degToRad(56);
const DIM = new THREE.Color("#e9e9ec");
const PIPE_GRAY = new THREE.Color("#86868b");
const PIPE_DIM = new THREE.Color("#cfcfd4");
/** Đường của hướng 1 khi hướng 2 đang được kể. */
const SOFT = new THREE.Color("#e2a88b");
const ZONE = new THREE.Color("#ebebef");
const ZONE_ON = new THREE.Color("#fbe9de");

const ease = (t: number) => 1 - (1 - t) ** 3;
const clamp = (t: number) => Math.min(1, Math.max(0, t));

function outlineShape(kind: Kind, w: number, d: number) {
  const pts: Pt[] =
    kind === "gate"
      ? [[0, d], [w, 0], [0, -d], [-w, 0]]
      : kind === "data"
        ? [[-w + 0.3, d], [w, d], [w - 0.3, -d], [-w, -d]]
        : [[-w, d], [w, d], [w, -d], [-w, -d]];
  return rounded(pts, kind === "pill" ? d * 0.98 : kind === "block" ? 0.17 : 0.1);
}

function rounded(pts: Pt[], r: number) {
  const shape = new THREE.Shape();
  pts.forEach((p, i) => {
    const prev = pts[(i + pts.length - 1) % pts.length];
    const next = pts[(i + 1) % pts.length];
    const toward = (q: Pt): Pt => {
      const len = Math.hypot(q[0] - p[0], q[1] - p[1]);
      return [p[0] + ((q[0] - p[0]) * r) / len, p[1] + ((q[1] - p[1]) * r) / len];
    };
    const a = toward(prev);
    const b = toward(next);
    if (i) shape.lineTo(...a);
    else shape.moveTo(...a);
    shape.quadraticCurveTo(p[0], p[1], b[0], b[1]);
  });
  shape.closePath();
  return shape;
}

const solids = new Map<Kind, THREE.ExtrudeGeometry>();
function solid(kind: Kind) {
  let geo = solids.get(kind);
  if (!geo) {
    const bevel = 0.05;
    geo = new THREE.ExtrudeGeometry(outlineShape(kind, HALF_W - bevel, (kind === "gate" ? GATE_D : HALF_D) - bevel), {
      depth: HEIGHT - 2 * bevel,
      bevelThickness: bevel,
      bevelSize: bevel,
      bevelSegments: 5,
      curveSegments: 14,
    });
    geo.translate(0, 0, bevel);
    geo.rotateX(-Math.PI / 2);
    solids.set(kind, geo);
  }
  return geo;
}

function wrap(ctx: CanvasRenderingContext2D, text: string, width: number) {
  if (text.includes("\n")) return text.split("\n");
  if (ctx.measureText(text).width <= width) return [text];
  // Chia hai dòng cân nhau nhất.
  const words = text.split(" ");
  let best = [text];
  let least = Infinity;
  for (let i = 1; i < words.length; i++) {
    const lines = [words.slice(0, i).join(" "), words.slice(i).join(" ")];
    const longest = Math.max(...lines.map((l) => ctx.measureText(l).width));
    if (longest < least) [best, least] = [lines, longest];
  }
  return best;
}

/** Nhãn chữ vẽ lên canvas rồi dán lên mặt phẳng nằm ngang. */
class Label {
  readonly mesh: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>;
  private canvas = document.createElement("canvas");
  private texture = new THREE.CanvasTexture(this.canvas);
  private w: number;
  constructor(w: number, d: number, anisotropy: number) {
    this.w = w;
    this.canvas.width = Math.round(w * 320);
    this.canvas.height = Math.round(d * 320);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.anisotropy = anisotropy;
    this.mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ map: this.texture, transparent: true, depthWrite: false, toneMapped: false }),
    );
    this.mesh.renderOrder = 3;
  }
  draw(text: string, color: string, size: number, weight = 600, italic = false) {
    const ctx = this.canvas.getContext("2d")!;
    const { width, height } = this.canvas;
    ctx.clearRect(0, 0, width, height);
    const unit = width / this.w;
    let px = size * unit;
    const font = () => (ctx.font = `${italic ? "italic " : ""}${weight} ${px}px ${FONT}`);
    font();
    let lines = wrap(ctx, text, width * 0.94);
    const longest = Math.max(...lines.map((l) => ctx.measureText(l).width));
    if (longest > width * 0.97) {
      px *= (width * 0.97) / longest;
      font();
    }
    lines = lines.slice(0, 2);
    ctx.fillStyle = color;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const line = px * 1.16;
    lines.forEach((l, i) => ctx.fillText(l, width / 2, height / 2 + (i - (lines.length - 1) / 2) * line + px * 0.04));
    this.texture.needsUpdate = true;
  }
  dispose() {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    this.texture.dispose();
  }
}

type Block = {
  node: Node;
  group: THREE.Group;
  body: THREE.Mesh<THREE.ExtrudeGeometry, THREE.MeshPhysicalMaterial>;
  label: Label;
  halo: THREE.Sprite | THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>;
  shown: number;
  want: number;
  delay: number;
  tint: number;
  wantTint: number;
  text: string;
  lift: number;
  hot: number;
  dim: number;
};

type Line = {
  edge: Edge;
  key: string;
  curve: THREE.CurvePath<THREE.Vector3>;
  length: number;
  tube: THREE.Mesh<THREE.TubeGeometry, THREE.MeshStandardMaterial>;
  tip: THREE.Mesh<THREE.ConeGeometry, THREE.MeshStandardMaterial>;
  tag?: Label;
  /** Phần đường đã đi qua, tô cam. */
  ink?: THREE.Mesh<THREE.TubeGeometry, THREE.MeshBasicMaterial>;
  inked: number;
  shown: number;
  want: number;
  delay: number;
};

function curveOf(pts: Pt[], y: number) {
  const path = new THREE.CurvePath<THREE.Vector3>();
  const v = (p: Pt) => new THREE.Vector3(p[0], y, p[1]);
  const clean = pts.filter((p, i) => !i || Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1e-3);
  let from = v(clean[0]);
  for (let i = 1; i < clean.length; i++) {
    const corner = v(clean[i]);
    if (i === clean.length - 1) {
      path.add(new THREE.LineCurve3(from, corner));
      break;
    }
    const next = v(clean[i + 1]);
    const r = Math.min(0.3, corner.distanceTo(v(clean[i - 1])) / 2, corner.distanceTo(next) / 2);
    const a = corner.clone().lerp(v(clean[i - 1]), r / corner.distanceTo(v(clean[i - 1])));
    const b = corner.clone().lerp(next, r / corner.distanceTo(next));
    path.add(new THREE.LineCurve3(from, a));
    path.add(new THREE.QuadraticBezierCurve3(a, corner, b));
    from = b;
  }
  return path;
}

const glow = () => {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(128, 128, 20, 128, 128, 128);
  g.addColorStop(0, "rgba(255,255,255,1)");
  g.addColorStop(0.45, "rgba(255,255,255,.55)");
  g.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(c);
};

/** Khối nào làm gì với tấm vải, và dừng ở đó bao lâu (giây). */
export type Act = "build" | "press" | "check" | "keep" | "plan";
export function actOf(id: string): Act {
  if (["place", "alns", "beam", "draft", "cols", "mixed", "build"].includes(id)) return "build";
  if (["press", "move", "patch", "fix"].includes(id)) return "press";
  return id === "valid" ? "check" : id === "keep" ? "keep" : "plan";
}
const HOLD: Record<Act, number> = { build: 6, press: 2.4, check: 2.2, keep: 2.6, plan: 1 };
/** Khối vừa thêm được dừng lâu hơn để kịp đọc. */
const FRESH = 1.9;
const REST = 3;
/** Chờ một chút khi sang mục khác, người xem có thể chỉ lướt qua. */
const START = 1.2;
/** Hướng 1 chạy một mạch: dừng ở mỗi khối, rồi đi hết đường nối. */
const LEAD = [0.4, 0.5];
/** `lead` là đoạn hướng 1 chạy trước, khi đó `t` tính cho cả đoạn. */
export type Beat = { id: string; act: Act | "lead"; t: number; index: number; walk: string[]; lead: number };
type Zone = { panel: THREE.Mesh<THREE.ShapeGeometry, THREE.MeshBasicMaterial>; labels: [Label, Label]; shown: number; on: number; text: string };

export class Stage {
  /** Khối người xem đang rê chuột vào. */
  onNode: (id: string | null) => void = () => {};
  /** Gọi mỗi khung hình khi một khối đang sáng. */
  onBeat: (beat: Beat) => void = () => {};
  running = true;
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(13, 1, 1, 300);
  private blocks = new Map<string, Block>();
  private lines = new Map<string, Line>();
  private leaving: Line[] = [];
  private walk: string[] = [];
  private lead = 0;
  private zones: Zone[] = [];
  private index = 0;
  private clock = 0;
  private moving = false;
  private pause = 0;
  private step = -1;
  private overview = false;
  private target = new THREE.Vector3(0, 0, 4);
  private distance = 40;
  private goal = new THREE.Vector3(0, 0, 4);
  private goalDistance = 40;
  private sway = new THREE.Vector2();
  private swayGoal = new THREE.Vector2();
  private pointer: THREE.Vector2 | null = null;
  private hovered: string | null = null;
  private last = 0;
  private placed = false;
  private calm: boolean;
  private host: HTMLElement;
  private halo = glow();

  constructor(host: HTMLElement, calm: boolean) {
    this.host = host;
    this.calm = calm;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.VSMShadowMap;
    this.renderer.toneMapping = THREE.NoToneMapping;
    host.append(this.renderer.domElement);
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.46;

    const sun = new THREE.DirectionalLight("#ffffff", 2.05);
    sun.position.set(-9, 17, -3);
    sun.target.position.set(0, 0, 5);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.radius = 7;
    sun.shadow.blurSamples = 16;
    sun.shadow.bias = -0.0006;
    Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 4, far: 34 });
    this.scene.add(sun, sun.target);

    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.ShadowMaterial({ opacity: 0.24 }));
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    this.scene.add(floor);

    for (const n of NODES) this.addBlock(n);
    for (const z of ZONES) {
      const panel = new THREE.Mesh(
        new THREE.ShapeGeometry(rounded(z.pts.map(([x, y]): Pt => [x, -y]), 0.38)).rotateX(-Math.PI / 2),
        new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }),
      );
      panel.position.y = -0.01;
      panel.renderOrder = -1;
      const sharp = this.renderer.capabilities.getMaxAnisotropy();
      const title = new Label(2.3, 0.6, sharp);
      const sub = new Label(2.3, 0.8, sharp);
      title.draw(z.title, "#1d1d1f", 0.42, 650);
      title.mesh.position.set(z.at[0], 0.006, z.at[1]);
      sub.mesh.position.set(z.at[0], 0.006, z.at[1] + 0.66);
      this.scene.add(panel, title.mesh, sub.mesh);
      this.zones.push({ panel, labels: [title, sub], shown: 0, on: 0, text: "" });
    }

    new ResizeObserver(() => this.resize()).observe(host);
    this.resize();
    const el = this.renderer.domElement;
    el.addEventListener("pointermove", (e) => {
      const box = el.getBoundingClientRect();
      const p = new THREE.Vector2(((e.clientX - box.left) / box.width) * 2 - 1, 1 - ((e.clientY - box.top) / box.height) * 2);
      this.pointer = p;
      if (!calm && e.pointerType === "mouse") this.swayGoal.copy(p);
    });
    el.addEventListener("pointerleave", () => {
      this.pointer = null;
      this.swayGoal.set(0, 0);
    });
    this.renderer.setAnimationLoop((t) => this.tick(t));
  }

  private addBlock(n: Node) {
    const group = new THREE.Group();
    group.position.set(n.x, 0, n.z);
    const body = new THREE.Mesh(
      solid(n.kind),
      new THREE.MeshPhysicalMaterial({
        color: WHITE, roughness: 0.5, specularIntensity: 0.45, clearcoat: 0.12, clearcoatRoughness: 0.4, transparent: true, opacity: 0,
      }),
    );
    body.castShadow = body.receiveShadow = !n.outer;
    body.userData.id = n.id;
    const gate = n.kind === "gate";
    const label = new Label(gate ? 1.62 : n.kind === "data" ? 1.86 : 2.12, gate ? 0.8 : 0.86, this.renderer.capabilities.getMaxAnisotropy());
    label.mesh.position.y = HEIGHT + 0.008;
    const halo = new THREE.Mesh(
      new THREE.PlaneGeometry(HALF_W * 3.3, (gate ? GATE_D : HALF_D) * 4.4).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ map: this.halo, color: RUN, transparent: true, opacity: 0, depthWrite: false, toneMapped: false }),
    );
    halo.position.y = 0.012;
    halo.renderOrder = 1;
    group.add(body, label.mesh, halo);
    group.visible = false;
    this.scene.add(group);
    this.blocks.set(n.id, {
      node: n, group, body, label, halo, shown: 0, want: 0, delay: 0, tint: 0, wantTint: 0, text: "", lift: 0, hot: 0, dim: 0,
    });
  }

  private addLine(edge: Edge, delay: number): Line {
    const curve = curveOf(edge.pts, PIPE);
    const length = curve.getLength();
    const color = edge.outer ? "#d6d6d6" : "#86868b";
    const paint = () => new THREE.MeshStandardMaterial({ color, roughness: 0.6 });
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, Math.ceil(length * 12), 0.04, 10), paint());
    const tip = new THREE.Mesh(new THREE.ConeGeometry(0.115, 0.27, 20), paint());
    const end = curve.getPointAt(1);
    const dir = curve.getTangentAt(1);
    tip.position.copy(end).addScaledVector(dir, -0.135);
    tip.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
    tube.castShadow = tip.castShadow = !edge.outer;
    this.scene.add(tube, tip);
    const line: Line = { edge, key: JSON.stringify(edge.pts), curve, length, tube, tip, shown: 0, want: 1, delay, inked: 0 };
    if (edge.label) {
      const wide = edge.label.text.length > 3;
      line.tag = new Label(wide ? 0.86 : 0.5, 0.36, this.renderer.capabilities.getMaxAnisotropy());
      line.tag.draw(edge.label.text, edge.outer && edge.label.text === "QR" ? "#86868b" : "#707070", 0.23, 500, true);
      line.tag.mesh.position.set(edge.label.at[0], PIPE, edge.label.at[1]);
      this.scene.add(line.tag.mesh);
    }
    return line;
  }

  private dropLine(line: Line) {
    this.scene.remove(line.tube, line.tip);
    line.tube.geometry.dispose();
    line.tube.material.dispose();
    line.tip.geometry.dispose();
    line.tip.material.dispose();
    if (line.ink) {
      this.scene.remove(line.ink);
      line.ink.geometry.dispose();
      line.ink.material.dispose();
    }
    if (line.tag) {
      this.scene.remove(line.tag.mesh);
      line.tag.dispose();
    }
  }

  /** Chuyển sơ đồ sang mục `step`. `overview` nhìn toàn hệ thống và không tô khối mới. */
  show(step: number, overview: boolean) {
    if (step === this.step && overview === this.overview) return this.restart(START);
    const first = this.step < 0;
    this.step = step;
    this.overview = overview;
    let order = 0;
    for (const b of this.blocks.values()) {
      const state = stateAt(b.node, step);
      const fresh = !overview && isNew(b.node, step);
      if (state) {
        const color = b.node.outer ? "#707070" : fresh ? "#ffffff" : "#1d1d1f";
        const text = state.label + color;
        if (text !== b.text) {
          b.text = text;
          b.label.draw(state.label, color, b.node.kind === "gate" ? 0.225 : 0.25, 600);
        }
        if (!b.want) b.delay = first ? 0 : 0.25 + 0.09 * order++;
      }
      b.want = state ? 1 : 0;
      b.wantTint = fresh ? 1 : 0;
    }
    const g = GRAPHS[step];
    for (const [id, line] of this.lines) {
      const next = g.edges.get(id);
      if (!next || JSON.stringify(next.pts) !== line.key) {
        line.want = 0;
        this.leaving.push(line);
        this.lines.delete(id);
      }
    }
    for (const [id, edge] of g.edges) if (!this.lines.has(id)) this.lines.set(id, this.addLine(edge, first ? 0 : 0.45));

    this.walk = g.walk;
    this.lead = g.lead;
    if (g.lead)
      ZONES.forEach((z, i) => {
        const text = z.notes.findLast(([at]) => at <= step)![1];
        if (text !== this.zones[i].text) this.zones[i].labels[1].draw(text, "#707070", 0.235, 500);
        this.zones[i].text = text;
      });
    this.restart(START);
    this.aim();
  }

  /** Dừng lộ trình trong lúc người xem còn đang lướt. */
  halt() {
    this.restart(Infinity);
  }

  private restart(pause: number) {
    this.index = 0;
    this.clock = 0;
    this.moving = false;
    this.pause = pause;
    for (const line of this.lines.values()) line.inked = 0;
  }

  /** Mỗi lúc chỉ một khối sáng, hoặc một đường nối đang được tô. */
  private advance(dt: number) {
    if (this.pause > 0) {
      this.pause -= dt;
      if (this.pause <= 0 && this.index) this.restart(0);
      return;
    }
    this.clock += dt;
    const { index, walk, lead } = this;
    const id = walk[index];
    const early = index < lead;
    if (early) {
      const done = index * (LEAD[0] + LEAD[1]) + (this.moving ? LEAD[0] : 0) + this.clock;
      this.onBeat({ id, act: "lead", t: clamp(done / (lead * (LEAD[0] + LEAD[1]))), index, walk, lead });
    }
    if (this.moving) {
      const line = this.lines.get(`${id}>${walk[index + 1]}`);
      const time = early ? LEAD[1] : line ? THREE.MathUtils.clamp(line.length / 7, 0.5, 1.1) : 0;
      if (line) line.inked = clamp(this.clock / (time || 1));
      if (this.clock < time) return;
      this.index++;
      this.clock = 0;
      this.moving = false;
      return;
    }
    const act = actOf(id);
    const node = this.blocks.get(id)?.node;
    const fresh = act === "plan" && node && !this.overview && isNew(node, this.step);
    const t = clamp(this.clock / (early ? LEAD[0] : fresh ? FRESH : HOLD[act]));
    if (!early) this.onBeat({ id, act, t, index, walk, lead });
    if (t < 1) return;
    this.clock = 0;
    if (this.index === this.walk.length - 1) this.pause = REST;
    else this.moving = true;
  }

  /** Đặt máy quay để khung cần nhìn vừa khít vùng vẽ. */
  private aim() {
    const step = Math.max(0, this.step);
    const narrow = this.host.clientWidth < 700;
    let box = this.overview ? { x0: -7.9, x1: 7.9, z0: -4.3, z1: 18 } : frame(step);
    const focus = this.running && !this.calm ? this.blocks.get(this.walk[this.index])?.node : null;
    if (narrow && focus && this.index < this.lead) box = { x0: -8, x1: 1.7, z0: -2.3, z1: 9.6 };
    else if (narrow && (focus || !this.overview)) {
      const fresh = NODES.filter((n) => isNew(n, step));
      const x = focus && this.placed ? focus.x : fresh.length ? fresh.reduce((a, n) => a + n.x, 0) / fresh.length : 0;
      const z = focus && this.placed ? focus.z : fresh.length ? fresh.reduce((a, n) => a + n.z, 0) / fresh.length : 3.6;
      box = { x0: x - 3.1, x1: x + 3.1, z0: z - 2.8, z1: z + 2.8 };
    }
    const right = new THREE.Vector3(1, 0, 0);
    const back = new THREE.Vector3(0, Math.sin(TILT), Math.cos(TILT));
    const up = new THREE.Vector3().crossVectors(back, right);
    const tanV = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const tanH = tanV * this.camera.aspect;
    const foot = 0.02;
    const center = new THREE.Vector3((box.x0 + box.x1) / 2, 0, (box.z0 + box.z1) / 2);
    let distance = 0;
    for (let pass = 0; pass < 3; pass++) {
      distance = 0;
      let lo = Infinity;
      let hi = -Infinity;
      const corners = [box.x0, box.x1].flatMap((x) => [box.z0, box.z1].map((z) => new THREE.Vector3(x, 0, z).sub(center)));
      for (const c of corners) {
        const depth = c.dot(back);
        distance = Math.max(distance, Math.abs(c.dot(right)) / tanH + depth, Math.abs(c.dot(up)) / (tanV * (1 - foot)) + depth);
      }
      for (const c of corners) {
        const y = c.dot(up) / (distance - c.dot(back));
        lo = Math.min(lo, y);
        hi = Math.max(hi, y);
      }
      // Dời tâm để phần trên và phần dưới chừa lề bằng nhau.
      center.z -= (((lo + hi) / 2) * distance) / Math.sin(TILT);
      if (pass === 2) center.z += (foot * tanV * distance) / Math.sin(TILT);
    }
    this.goal.copy(center);
    this.goalDistance = distance;
    if (!this.placed || this.calm) {
      this.target.copy(this.goal);
      this.distance = this.goalDistance;
    }
  }

  private resize() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.aim();
  }

  private tick(now: number) {
    const dt = Math.min(0.05, (now - this.last) / 1000 || 0);
    this.last = now;
    if (this.step < 0) return;
    const quick = this.calm ? 1e3 : 1;

    const lit = this.running || !this.calm;
    for (const b of this.blocks.values()) {
      if (b.delay > 0 && b.want) b.delay -= dt * quick;
      else b.shown = clamp(b.shown + (b.want ? dt * 1.7 : -dt * 3) * quick);
      b.tint += (b.wantTint - b.tint) * Math.min(1, dt * 5 * quick);
      // Khối đang sáng nhô lên và giữ nguyên tới khi xong việc.
      const live = lit && !this.moving && this.walk[this.index] === b.node.id;
      const onWalk = this.walk.includes(b.node.id);
      b.hot += ((live ? 1 : 0) - b.hot) * Math.min(1, dt * 7);
      b.dim += ((lit && !b.wantTint && !onWalk && !(this.lead && b.node.x) ? 1 : 0) - b.dim) * Math.min(1, dt * 4);
      const press = b.hot;
      const k = ease(b.shown);
      b.group.visible = b.shown > 0;
      if (!b.group.visible) continue;
      b.group.position.y = b.want ? (1 - k) * 1.9 + press * 0.24 : -(1 - k) * 0.5;
      b.group.scale.setScalar(0.86 + 0.14 * k);
      const full = b.node.outer && !this.walk.includes(b.node.id) ? (this.overview ? 0.72 : 0.38) : 1;
      b.body.material.opacity = k * full;
      b.body.material.transparent = k * full < 1;
      b.body.material.depthWrite = !b.node.outer || onWalk;
      b.body.castShadow = (!b.node.outer || onWalk) && k > 0.5;
      b.body.material.color.lerpColors(WHITE, BLUE, b.tint).lerp(DIM, b.dim * 0.55);
      b.label.mesh.material.opacity = k * (b.node.outer && !onWalk ? (this.overview ? 0.95 : 0.55) : 1 - 0.45 * b.dim);
      b.halo.material.opacity = press * 0.85;
    }

    for (const line of [...this.lines.values(), ...this.leaving]) {
      if (line.delay > 0 && line.want) line.delay -= dt * quick;
      else line.shown = clamp(line.shown + (line.want ? dt * 1.8 : -dt * 5) * quick);
      const count = line.tube.geometry.index!.count;
      const ring = 10 * 6;
      line.tube.geometry.setDrawRange(0, Math.round((count / ring) * ease(line.shown)) * ring);
      line.tip.scale.setScalar(Math.max(0.001, clamp(line.shown * 4 - 3)));
      if (line.tag) line.tag.mesh.material.opacity = line.shown * (line.edge.outer && !this.overview && line.edge.label!.text === "QR" ? 0.5 : 1);
    }
    this.zones.forEach((z, i) => {
      z.shown += ((this.lead ? 1 : 0) - z.shown) * Math.min(1, dt * 4 * quick);
      // Khi kể hướng 2, hướng 1 vẫn sáng nhẹ vì nó còn đang chạy.
      const second = this.index >= this.lead;
      const on = !lit || !this.running ? 0 : i ? (second ? 1 : 0) : second ? 0.4 : 1;
      z.on += (on - z.on) * Math.min(1, dt * 4);
      z.panel.visible = z.labels[0].mesh.visible = z.labels[1].mesh.visible = z.shown > 0.01;
      z.panel.material.color.lerpColors(ZONE, ZONE_ON, z.on);
      z.panel.material.opacity = z.shown;
      for (const l of z.labels) l.mesh.material.opacity = z.shown;
    });
    const rest = this.walk.slice(this.lead);
    const along = (walk: string[], e: Edge) => walk.some((id, i) => id === e.from && walk[i + 1] === e.to);
    for (const line of this.lines.values()) {
      const lap = line.inked >= 1;
      const path = along(this.walk, line.edge);
      const tone = this.index >= this.lead && !along(rest, line.edge) ? SOFT : RUN;
      line.tip.material.emissive.copy(tone).multiplyScalar(lap ? 0.75 : 0);
      // Nhiều đường chung một đoạn ống. Hạ đường ngoài lộ trình xuống để hai màu không lẫn vào nhau.
      line.tube.position.y = path ? 0 : -0.02;
      if (!line.edge.outer)
        for (const m of [line.tube.material, line.tip.material]) m.color.lerp(path || !lit || this.lead ? PIPE_GRAY : PIPE_DIM, Math.min(1, dt * 4));
      if (path && line.inked && !line.ink) {
        line.ink = new THREE.Mesh(
          new THREE.TubeGeometry(line.curve, Math.ceil(line.length * 16), 0.066, 10),
          new THREE.MeshBasicMaterial({ color: RUN, toneMapped: false }),
        );
        this.scene.add(line.ink);
      }
      if (line.ink) {
        const rings = line.ink.geometry.index!.count / 60;
        line.ink.visible = line.inked > 0;
        line.ink.material.color.lerp(tone, tone === RUN ? 1 : Math.min(1, dt * 3));
        line.ink.geometry.setDrawRange(0, Math.round(rings * line.inked) * 60);
      }
      if (lap) line.tip.material.color.copy(tone).multiplyScalar(0.25);
    }
    this.leaving = this.leaving.filter((line) => line.shown > 0 || (this.dropLine(line), false));

    if (this.running) {
      this.advance(dt);
      if (this.host.clientWidth < 700) this.aim();
    }

    const pace = Math.min(1, dt * (this.host.clientWidth < 700 ? 1.8 : 2.6) * quick);
    this.target.lerp(this.goal, pace);
    this.distance += (this.goalDistance - this.distance) * pace;
    this.sway.lerp(this.swayGoal, Math.min(1, dt * 3));
    this.placed = true;
    const tilt = TILT - this.sway.y * 0.05;
    const turn = this.sway.x * 0.09;
    this.camera.position.set(
      this.target.x + Math.sin(turn) * Math.cos(tilt) * this.distance,
      Math.sin(tilt) * this.distance,
      this.target.z + Math.cos(turn) * Math.cos(tilt) * this.distance,
    );
    this.camera.lookAt(this.target);

    this.pick();
    this.renderer.render(this.scene, this.camera);
  }

  private ray = new THREE.Raycaster();
  private pick() {
    let id: string | null = null;
    if (this.pointer) {
      this.ray.setFromCamera(this.pointer, this.camera);
      const bodies = [...this.blocks.values()].filter((b) => b.shown > 0.9).map((b) => b.body);
      id = (this.ray.intersectObjects(bodies, false)[0]?.object.userData.id as string) ?? null;
    }
    if (id !== this.hovered) {
      this.hovered = id;
      this.onNode(id);
    }
  }
}

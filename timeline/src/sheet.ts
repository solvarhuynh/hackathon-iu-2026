import * as THREE from "three";
import raw from "./sheets.json";
import { STEPS } from "./data.ts";

type Piece = [type: number, x: number, y: number, angle: number, set: number];
type Sim = { kits: number; util: number; pieces: Piece[] };
const DATA = raw as unknown as { name: string; shapes: [number, number][][]; sims: Record<string, Sim> };
export const SHEET_NAME = DATA.name;

const KEYS = Object.keys(DATA.sims).filter((k) => k !== "branch").map(Number).sort((a, b) => a - b);
/**
 * Sơ đồ của mục, sơ đồ đang giữ lúc vào mục, và mục đã sinh ra sơ đồ đó.
 * Mục không thêm bộ nào trên tấm mẫu thì vào và ra cùng một sơ đồ.
 */
export function simOf(step: number): { sim: Sim; before: Sim | null; from: number } {
  if (STEPS[step].branch) return { sim: DATA.sims.branch, before: null, from: step };
  const at = KEYS.findLastIndex((k) => k <= step);
  const sim = DATA.sims[KEYS[at]];
  return { sim, before: KEYS[at] < step ? sim : at ? DATA.sims[KEYS[at - 1]] : null, from: KEYS[at] };
}

/** Sơ đồ hướng 1 đang giữ khi hướng 2 vào cuộc, hoặc null nếu mục chỉ có một hướng. */
export function groundOf(step: number) {
  const race = STEPS[step].branch ? undefined : STEPS.slice(0, step + 1).findLast((s) => s.race)?.race;
  return race ? Object.values(DATA.sims).find((s) => s.kits === race.ground)! : null;
}

// Một họ xanh của vải, để màu cam chỉ dành cho phần đang diễn ra.
const TINTS = ["#2f6fd6", "#8fb4ea", "#1f4585", "#b7cbe8", "#5c8edb", "#6d819f", "#a3b3c9", "#3b5c91", "#c6d2e3", "#7ba1cb", "#50709b", "#d5deea"].map(
  (c) => new THREE.Color(c),
);
const WHITE = new THREE.Color("#ffffff");
const HOT = new THREE.Color("#e2621b");
const MM = 0.001;
const THICK = 0.045;
const DROP = 0.07;
const clamp = (t: number) => Math.min(1, Math.max(0, t));

export class Sheet {
  /** Phần mảnh đã đặt, độ dài thừa của nháp, vị trí vạch quét, độ sáng của bộ mới. */
  private state = { fill: 1, extra: 0, scan: -1, flash: 0 };
  private sim: Sim | null = null;
  private fresh = Infinity;
  private dirty = true;
  private renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(12, 1, 1, 120);
  private meshes: THREE.InstancedMesh[];
  private bar: THREE.Mesh;
  /** Mép phải của tấm, hiện khi nháp còn thò ra ngoài. */
  private edge: THREE.Mesh;
  private host: HTMLElement;

  constructor(host: HTMLElement) {
    this.host = host;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.toneMapping = THREE.NoToneMapping;
    host.append(this.renderer.domElement);
    this.scene.add(new THREE.HemisphereLight("#ffffff", "#c9ced8", 1.7));
    const sun = new THREE.DirectionalLight("#ffffff", 1.9);
    sun.position.set(-1.5, 7, -2.6);
    sun.target.position.set(3, 0, 0.75);
    sun.castShadow = true;
    sun.shadow.mapSize.set(4096, 2048);
    sun.shadow.radius = 2;
    sun.shadow.normalBias = 0.004;
    Object.assign(sun.shadow.camera, { left: -4.4, right: 4.4, top: 2, bottom: -2, near: 1, far: 14 });
    this.scene.add(sun, sun.target);

    const cloth = new THREE.Mesh(new THREE.BoxGeometry(6, 0.06, 1.5), new THREE.MeshLambertMaterial({ color: "#ffffff" }));
    cloth.position.set(3, -0.03, 0.75);
    cloth.receiveShadow = cloth.castShadow = true;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 20).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: 0.2 }));
    floor.position.y = -0.1;
    floor.receiveShadow = true;
    this.scene.add(cloth, floor);

    const most = DATA.shapes.map((_, t) => Math.max(...Object.values(DATA.sims).map((s) => s.pieces.filter((p) => p[0] === t).length)));
    this.meshes = DATA.shapes.map((pts, t) => {
      // Trục y của dữ liệu là chiều sâu z của cảnh.
      const shape = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x * MM, -y * MM)));
      const geo = new THREE.ExtrudeGeometry(shape, { depth: THICK, bevelEnabled: false }).rotateX(-Math.PI / 2);
      const mesh = new THREE.InstancedMesh(geo, new THREE.MeshLambertMaterial(), most[t]);
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.frustumCulled = false;
      this.scene.add(mesh);
      return mesh;
    });
    this.bar = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.03, 1.62), new THREE.MeshBasicMaterial({ color: HOT, toneMapped: false }));
    this.edge = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.012, 1.62), new THREE.MeshBasicMaterial({ color: "#1d1d1f", toneMapped: false }));
    this.edge.position.set(6, THICK + 0.02, 0.75);
    this.scene.add(this.bar, this.edge);
    new ResizeObserver(() => this.resize()).observe(host);
    this.resize();
    this.renderer.setAnimationLoop(() => this.draw());
  }

  /** `fresh`: các bộ có số lớn hơn sẽ sáng lên khi được giữ lại. */
  use(sim: Sim, fresh = Infinity) {
    if (sim !== this.sim || fresh !== this.fresh) this.dirty = true;
    this.sim = sim;
    this.fresh = fresh;
  }
  get empty() {
    return !this.state.fill;
  }
  set(next: Partial<Sheet["state"]>) {
    for (const [k, v] of Object.entries(next) as [keyof Sheet["state"], number][])
      if (this.state[k] !== v) {
        this.state[k] = v;
        this.dirty = true;
      }
  }

  private resize() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    const tilt = THREE.MathUtils.degToRad(63);
    const tan = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    // Chừa bên phải cho phần nháp thò ra ngoài tấm.
    const far = Math.max(6.62 / 2 / (tan * this.camera.aspect), 1.72 / 2 / tan) + 0.4;
    this.camera.position.set(3.17, Math.sin(tilt) * far, 0.78 + Math.cos(tilt) * far);
    this.camera.lookAt(3.17, 0, 0.78);
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }

  private draw() {
    if (!this.dirty || !this.sim) return;
    this.dirty = false;
    const { fill, extra, scan, flash } = this.state;
    const { pieces } = this.sim;
    const counts = this.meshes.map(() => 0);
    const pos = new THREE.Vector3();
    const turn = new THREE.Quaternion();
    const size = new THREE.Vector3();
    const m = new THREE.Matrix4();
    const up = new THREE.Vector3(0, 1, 0);
    const tint = new THREE.Color();
    pieces.forEach(([t, x, y, a, set], i) => {
      const k = clamp((fill * (1 + DROP) - i / pieces.length) / DROP);
      if (!k) return;
      const e = 1 - (1 - k) ** 3;
      const lift = flash && set > this.fresh ? flash * 0.05 : 0;
      pos.set(x * MM * (1 + extra), 0.002 + (1 - e) * 0.55 + lift, y * MM);
      turn.setFromAxisAngle(up, -a);
      m.compose(pos, turn, size.setScalar(0.6 + 0.4 * e));
      const at = counts[t]++;
      this.meshes[t].setMatrixAt(at, m);
      tint.copy(TINTS[t % TINTS.length]);
      // Mảnh đang rơi nhạt hơn, màu cam chỉ dành cho bộ vừa thêm.
      if (k < 1) tint.lerp(WHITE, (1 - k) * 0.6);
      if (set > this.fresh) tint.lerp(HOT, flash);
      this.meshes[t].setColorAt(at, tint);
    });
    this.meshes.forEach((mesh, t) => {
      mesh.count = counts[t];
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    });
    this.edge.visible = extra > 0;
    this.bar.visible = scan >= 0;
    this.bar.position.set(scan * 6, 0.09, 0.75);
    this.renderer.render(this.scene, this.camera);
  }
}

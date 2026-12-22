// The opening: a crew of small bots flies the museum in piece by piece, then hangs the page itself.
// Pieces are the separate solids already in the baked meshes, so nothing extra is downloaded.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

export const LIGHTS_ON = 5.1, DONE = 6.1; // seconds
const FLY = 1.25;                          // how long one piece takes to arrive
const PAGE_AT = 3.3;                       // when the crew starts on the page

type Plan = { off: THREE.Vector3; at: number; big: boolean };
type Load = { c: THREE.Vector3; top: number; p: Plan; keep: boolean };
type Tile = { el: HTMLElement; x: number; y: number; w: number; h: number; dx: number; dy: number; at: number };

const hash = (v: THREE.Vector3, k: number) => { const s = Math.sin(v.x * 12.9898 + v.y * 78.233 + v.z * 37.719 + k * 19.19) * 43758.5453; return s - Math.floor(s); };
const out = (k: number) => 1 - Math.pow(1 - THREE.MathUtils.clamp(k, 0, 1), 3);

/** Splits a mesh into its separate solids: vertices that share a position belong together. */
function solids(m: THREE.Mesh) {
  const pos = m.geometry.attributes.position, n = pos.count, up = new Int32Array(n).map((_, i) => i), seen = new Map<string, number>(), v = new THREE.Vector3();
  const find = (i: number) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  const at: THREE.Vector3[] = [];
  for (let i = 0; i < n; i++) {
    at.push(v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld).clone());
    const k = `${v.x.toFixed(2)},${v.y.toFixed(2)},${v.z.toFixed(2)}`, j = seen.get(k);
    if (j === undefined) seen.set(k, i); else up[find(i)] = find(j);
  }
  const ix = m.geometry.index!;
  for (let i = 0; i < ix.count; i += 3) { const a = find(ix.getX(i)); up[find(ix.getX(i + 1))] = a; up[find(ix.getX(i + 2))] = find(a); }
  const box = new Map<number, THREE.Box3>();
  for (let i = 0; i < n; i++) { const r = find(i); if (!box.has(r)) box.set(r, new THREE.Box3()); box.get(r)!.expandByPoint(at[i]); }
  return { n, root: (i: number) => find(i), box };
}

/** One crew member: white shell, dark visor, yellow hard hat. Returns its solid part and its glowing eyes. */
function bot() {
  const paint = (g: THREE.BufferGeometry, c: string, x = 0, y = 0, z = 0) => {
    const q = g.index ? g.toNonIndexed() : g; q.deleteAttribute("uv"); q.translate(x, y, z);
    const col = new THREE.Color(c), a = new Float32Array(q.attributes.position.count * 3);
    for (let i = 0; i < a.length; i += 3) col.toArray(a, i);
    return q.setAttribute("color", new THREE.BufferAttribute(a, 3));
  };
  const hat = new THREE.SphereGeometry(0.4, 18, 8, 0, Math.PI * 2, 0, Math.PI / 2); hat.scale(1.02, 0.72, 0.9);
  const arm = (s: number) => { const g = new THREE.CapsuleGeometry(0.06, 0.34, 3, 8); g.rotateZ(s * 0.28); return paint(g, "#1d2a34", s * 0.36, -0.42, 0.06); };
  const solid = mergeGeometries([
    paint(new RoundedBoxGeometry(0.76, 0.56, 0.62, 3, 0.2), "#f1f5f7", 0, 0.06, 0),
    paint(new RoundedBoxGeometry(0.6, 0.32, 0.1, 2, 0.05), "#0b1217", 0, 0.05, 0.29),
    paint(hat, "#ffd21a", 0, 0.24, 0), paint(new THREE.CylinderGeometry(0.46, 0.46, 0.05, 20), "#ffd21a", 0, 0.25, 0.05),
    paint(new RoundedBoxGeometry(0.42, 0.34, 0.36, 2, 0.12), "#f1f5f7", 0, -0.36, 0), arm(-1), arm(1),
  ])!;
  const eye = (x: number) => { const g = new THREE.SphereGeometry(0.055, 8, 6); g.scale(1, 1.5, 0.5); return paint(g, "#9fe2ff", x, 0.06, 0.35); };
  const jet = new THREE.CylinderGeometry(0.1, 0.02, 0.2, 8);
  return { solid, glow: mergeGeometries([eye(-0.13), eye(0.13), paint(jet, "#2ea8ff", 0, -0.64, 0)])! };
}

export function createBuild(scene: THREE.Scene, meshes: THREE.Mesh[], pics: THREE.Mesh[], t: { value: number }) {
  const loads: Load[] = [], boards = pics.map((m) => { const c = new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3()); return { m, c, home: m.position.clone(), p: null as Plan | null }; });
  const cut = meshes.map((m) => ({ m, s: solids(m) }));

  // The letters of the name go up left to right. Their faces and sides live in different meshes, so match them by place.
  const letters: number[] = [];
  for (const { m, s } of cut) if (m.name === "signs_glow_win") for (const b of s.box.values()) letters.push((b.min.x + b.max.x) / 2);
  letters.sort((a, b) => a - b);
  const slots = letters.filter((x, i) => !i || x - letters[i - 1] > 0.4);

  const isLetter = (c: THREE.Vector3, size: THREE.Vector3) => Math.abs(c.z + 21.2) < 0.5 && c.y > 13.4 && size.x < 5 && size.x > 0.5;

  const plan = (c: THREE.Vector3, size: THREE.Vector3): Plan => {
    const r = hash(c, 1), q = hash(c, 2), w = Math.max(size.x, size.y, size.z);
    if (w > 30 || c.y < -6.6 || (c.z > 2 && c.y < 6)) return { off: new THREE.Vector3(), at: -9, big: false }; // the ground, and the wall right under the camera, are already there
    const far = () => new THREE.Vector3((c.x + (r - 0.5) * 30 < 0 ? -1 : 1) * (16 + 16 * q), 15 + 12 * r, -6 + 18 * q);
    if (isLetter(c, size)) {
      let i = 0; slots.forEach((x, k) => { if (Math.abs(x - c.x) < Math.abs(slots[i] - c.x)) i = k; });
      return { off: new THREE.Vector3((i - slots.length / 2) * 2.4, 20, 10), at: 2.75 + i * 0.1, big: size.y > 2.4 };
    }
    if (w > 4.5 || (c.y > 0 && w > 3)) return { off: far(), at: c.y < 0 ? 0.2 + r * 1.3 : 0.5 + Math.min(1, c.y / 16) * 1.5 + r * 0.5, big: true };
    return { off: new THREE.Vector3((q - 0.5) * 3, 3 + 5 * r, 2 * q), at: c.y < 0 ? 0.7 + ((c.y + 6.4) / 6.4) * 1.1 + r * 1.1 : 1 + Math.min(1, c.y / 14) * 1.2 + r * 0.8, big: false };
  };

  const c = new THREE.Vector3(), size = new THREE.Vector3();
  for (const b of boards) { b.p = plan(b.c, size.set(8, 8, 1)); if (b.p.at > -9) b.p.at = Math.max(1.2, b.p.at); }
  for (const { m, s } of cut) {
    const plans = new Map<number, Plan>();
    for (const [k, b] of s.box) {
      b.getCenter(c); b.getSize(size);
      const near = boards.find((x) => x.c.distanceTo(c) < 1.4), p = near?.p ?? plan(c, size);
      plans.set(k, p);
      const letter = m.name === "signs_glow_win" && size.y > 2.4;
      if (letter || (p.big && p.at > -9 && m.name !== "signs_glow_win" && !isLetter(c, size))) {
        const many = size.x > 11 ? 3 : 1;
        for (let i = 0; i < many; i++) loads.push({ c: new THREE.Vector3(c.x + (many > 1 ? (i - 1) * size.x * 0.38 : 0), c.y, c.z + 0.6), top: size.y / 2, p, keep: letter });
      }
    }
    const a = new Float32Array(s.n * 4);
    for (let i = 0; i < s.n; i++) { const p = plans.get(s.root(i))!; a[i * 4] = p.off.x; a[i * 4 + 1] = p.off.y; a[i * 4 + 2] = p.off.z; a[i * 4 + 3] = p.at; }
    m.geometry.setAttribute("aFrom", new THREE.BufferAttribute(a, 4));
    m.frustumCulled = false;
  }
  if (loads.length > 130) { loads.sort((a, b) => +b.keep - +a.keep || hash(a.c, 5) - hash(b.c, 5)); loads.length = 130; }

  // ---------- the page: every [data-piece] is flown in as well ----------
  const tiles: Tile[] = [...document.querySelectorAll<HTMLElement>("[data-piece]")].map((el, i) => {
    const ink = document.createRange(); ink.selectNodeContents(el);
    const r = el.getBoundingClientRect(), w = Math.min(r.width, ink.getBoundingClientRect().width), top = r.top < innerHeight * 0.2, side = !top && r.left < innerWidth * 0.2 && r.height > 180;
    return { el, x: r.left, y: r.top, w, h: r.height, dx: side ? -r.right - 60 : (i % 2 ? 1 : -1) * innerWidth * 0.12, dy: side ? 0 : top ? -r.bottom - 120 : innerHeight - r.top + 140, at: PAGE_AT + i * 0.17 };
  }).filter((q) => q.w > 0);
  const hands = tiles.flatMap((q) => (q.w > 300 ? [0.14, 0.86] : [0.5]).map((f) => ({ q, f })));

  // ---------- crew ----------
  const g = bot(), N = loads.length + hands.length;
  const crew = new THREE.InstancedMesh(g.solid, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.45, metalness: 0.05 }), N);
  const eyes = new THREE.InstancedMesh(g.glow, new THREE.MeshBasicMaterial({ vertexColors: true, color: new THREE.Color(2.2, 2.2, 2.2) }), N);
  crew.frustumCulled = eyes.frustumCulled = false; crew.instanceMatrix = eyes.instanceMatrix; scene.add(crew, eyes);

  // Weld sparks where a piece lands
  const SP = 14, sp = new Float32Array(loads.length * SP * 3), sd = new Float32Array(loads.length * SP * 4);
  loads.forEach((l, i) => { for (let j = 0; j < SP; j++) { const k = i * SP + j; l.c.toArray(sp, k * 3); sp[k * 3 + 1] += (j % 2 ? 1 : -1) * l.top * 0.8; sd.set([(Math.random() - 0.5) * 9, 2 + Math.random() * 6, (Math.random() - 0.3) * 7, l.p.at + FLY * 0.86], k * 4); } });
  const sg = new THREE.BufferGeometry(); sg.setAttribute("position", new THREE.BufferAttribute(sp, 3)); sg.setAttribute("aGo", new THREE.BufferAttribute(sd, 4));
  const sparks = new THREE.Points(sg, new THREE.ShaderMaterial({
    uniforms: { uBuild: t }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 aGo; uniform float uBuild; varying float vK; void main(){ float k=(uBuild-aGo.w)/.55; vK=k<0.||k>1.?0.:1.-k; float s=max(k,0.)*.55; vec3 p=position+aGo.xyz*s+vec3(0.,-9.,0.)*s*s; vec4 v=viewMatrix*vec4(p,1.); gl_PointSize=vK*220./max(1.,-v.z); gl_Position=vK>0.?projectionMatrix*v:vec4(2.,2.,2.,1.); }`,
    fragmentShader: `varying float vK; void main(){ float d=length(gl_PointCoord-.5); gl_FragColor=vec4(mix(vec3(1.,.55,.12),vec3(1.,.95,.7),vK)*3.,smoothstep(.5,.1,d)*vK); }`,
  }));
  sparks.frustumCulled = false; scene.add(sparks);

  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), Z = new THREE.Vector3(), S = new THREE.Vector3();
  const put = (i: number, p: THREE.Vector3, s: number, yaw: number, tilt: number) => { M.compose(p, Q.setFromEuler(E.set(tilt * 0.35, yaw, tilt)), S.setScalar(s)); eyes.setMatrixAt(i, M); };

  return {
    frame(cam: THREE.PerspectiveCamera, W: number, H: number) {
      const now = t.value;
      for (const b of boards) if (b.p!.at > -9) { const k = out((now - b.p!.at) / FLY); b.m.visible = now > b.p!.at; b.m.position.copy(b.home).addScaledVector(b.p!.off, 1 - k); }
      loads.forEach((l, i) => {
        const k = (now - l.p.at) / FLY, away = Math.max(0, k - 1.12);
        P.copy(l.c).addScaledVector(l.p.off, 1 - out(k)); P.y += l.top + 1.25 + Math.sin(now * 5 + i) * 0.1;
        P.y += away * away * 16; P.x += Math.sign(l.p.off.x) * away * away * 20; P.z += away * 4;
        put(i, P, k < 0 ? 0 : 1.7 * THREE.MathUtils.clamp(1.9 - away, 0, 1), Math.atan2(cam.position.x - P.x, cam.position.z - P.z), THREE.MathUtils.clamp(l.p.off.x * 0.02 * (1 - out(k)) - Math.sign(l.p.off.x) * away * 0.5, -0.6, 0.6));
      });
      // The page's crew works close to the camera; the canvas is behind the page, so they hold each part by its edge.
      hands.forEach(({ q, f }, j) => {
        const k = (now - q.at) / FLY, e = 1 - out(k), away = Math.max(0, k - 1.1), low = q.y < H * 0.2;
        if (f <= 0.5) { q.el.style.translate = `${(q.dx * e).toFixed(1)}px ${(q.dy * e).toFixed(1)}px`; q.el.style.visibility = k > 0 ? "visible" : ""; }
        const px = q.x + q.w * f + q.dx * e, py = (low ? q.y + q.h + 26 : q.y - 38) + q.dy * e + Math.sin(now * 6 + j) * 2 + (low ? 1 : -1) * away * away * 420;
        P.set((px / W) * 2 - 1, 1 - (py / H) * 2, 0.5).unproject(cam); Z.copy(P).sub(cam.position).normalize();
        P.copy(cam.position).addScaledVector(Z, 6);
        put(loads.length + j, P, k < 0 ? 0 : (W < 800 ? 0.4 : 0.52) * THREE.MathUtils.clamp(2.2 - away, 0, 1), Math.atan2(-Z.x, -Z.z), q.dx * e * -0.0006 + Math.sin(now * 4 + j) * 0.06);
      });
      eyes.instanceMatrix.needsUpdate = true;
    },
    end() {
      for (const b of boards) { b.m.visible = true; b.m.position.copy(b.home); }
      for (const q of tiles) { q.el.style.translate = ""; q.el.style.visibility = ""; }
      for (const o of [crew, eyes, sparks]) { scene.remove(o); o.geometry.dispose(); (o.material as THREE.Material).dispose(); }
    },
  };
}

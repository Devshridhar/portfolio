// The 3D world: loads the baked museum, draws the live city around it and flies the camera.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { Reflector } from "three/addons/objects/Reflector.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { S, gesture, reducedMotion } from "./state";
import * as G from "./shaders";
import { codeScreen, plainScreen, posterTexture, signTexture } from "./posters";
import { createZari } from "./zari";
import { createBuild, DONE, LIGHTS_ON } from "./build";

// Same numbers as art/world.py.
const S0 = 19, H = 6.4, INSET = 1.8;
const half = (i: number) => S0 - INSET * i;
const ACCENT = ["#2ea8ff", "#ff2b4a", "#ffe11a", "#bfeaff", "#2ea8ff"];

// One camera stop per page. The camera spirals: `a` is the angle it faces, `r` its distance from the middle
// (negative = behind it), `y` its height; `tr`/`ty` where it looks. zx, zy, zd place Zari in front of it.
type Stop = { a: number; r: number; y: number; tr: number; ty: number; zx: number; zy: number; zd: number; zs: number };
const STOPS: Stop[] = [
  { a: 0, r: -33, y: 11.5, tr: 9, ty: 2.2, zx: 3.5, zy: -2.35, zd: 7.6, zs: 1.75 },
  ...[0, 1, 2, 3, 4].map((i) => {
    const f = -H * (i + 1);
    return { a: (i * Math.PI) / 2, r: half(i) - 10.4, y: f + 3.3, tr: half(i) + 2, ty: f + 1.1, zx: -1.12, zy: -2.5, zd: 5.2, zs: 1.22 };
  }),
];
// Zari's light and the ring: blue at ease, yellow thinking, red when something is wrong.
const MOOD = { calm: "#2ea8ff", happy: "#2ea8ff", think: "#ffd21a", alert: "#ff2b4a" };
const mix = (a: number, b: number, k: number) => a + (b - a) * k;
const ease = (k: number) => k * k * (3 - 2 * k);

export type Marker = { id: string; floor: number; x: number; y: number; show: boolean };
export type Handlers = { onProgress: (k: number) => void; onReady: () => void; onBuilt: () => void; onFrame: (m: Marker[], zari: { x: number; y: number; h: number }) => void; textures: Record<string, string> };

/** What metal and glass reflect: a dark gallery with a big soft lamp, two warm spots and a cool strip. */
function nightStudio() {
  const s = new THREE.Scene(); s.background = new THREE.Color("#080c10");
  const lamp = (w: number, h: number, x: number, y: number, z: number, c: string, k: number) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  lamp(7, 4, -5, 6, 6, "#ffe9cf", 5); lamp(2, 2, 6, 7, 2, "#ffd9a0", 9); lamp(0.6, 9, 8, 1, 4, "#7fc8ff", 7); lamp(10, 3, 0, 1, -9, "#23435c", 1.6); lamp(14, 14, 0, -7, 0, "#1b1d20", 1); lamp(1, 6, -8, 0, 1, "#cfe6ff", 3);
  return s;
}

export function createWorld(canvas: HTMLCanvasElement, on: Handlers) {
  const small = innerWidth < 800 || matchMedia("(pointer: coarse)").matches;
  const still = reducedMotion();
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance" });
  let dpr = Math.min(devicePixelRatio, small ? 1.25 : 1.5);
  renderer.setPixelRatio(dpr);
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1; // the same film response as the Blender previews
  const scene = new THREE.Scene();
  const cam = new THREE.PerspectiveCamera(60, 1, 0.1, 400);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(nightStudio(), 0.02).texture;

  let clock = 0, powerAt = 0;
  // The opening. `buildT` runs from 0 while the bots work; parts that don't take part read `builtT`.
  const PARTS = ["rim", "signs", "L0"], buildT = { value: 1e3 }, builtT = { value: 1e3 }, movers: THREE.Mesh[] = [], boards: THREE.Mesh[] = [];
  let build: ReturnType<typeof createBuild> | null = null, rate = 1, readyAt = 0;
  const T = { value: 0 }, power = { value: still ? 1 : 0 }, fogD = { value: 0.0095 };
  // Anything the visitor does fast-forwards the opening.
  const SKIP = ["scroll", "wheel", "touchmove", "keydown", "pointerdown"] as const;
  const skip = () => { rate = 9; };
  const built = () => {
    build!.end(); build = null; buildT.value = 1e3;
    for (const e of SKIP) removeEventListener(e, skip);
    gesture("cheer"); on.onBuilt();
  };

  const shared = { uT: T, uPower: power, uFog: fogD };

  scene.add(new THREE.Mesh(new THREE.SphereGeometry(300, 32, 20), new THREE.ShaderMaterial({ vertexShader: G.skyVert, fragmentShader: G.skyFrag, uniforms: shared, side: THREE.BackSide, depthWrite: false })));
  scene.children[0].frustumCulled = false;

  // Zari is lit live; everything else carries its light in textures.
  const key = new THREE.DirectionalLight("#f2f8ff", 1.25), rim = new THREE.DirectionalLight("#2ea8ff", 1.9), side3 = new THREE.DirectionalLight("#ffb37a", 0.7);
  scene.add(key, rim, side3, key.target, rim.target, side3.target, new THREE.HemisphereLight("#a9d8ff", "#1b2730", 0.35));

  // ---------- loading ----------
  const gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const texL = new THREE.TextureLoader();
  const markers: { id: string; floor: number; p: THREE.Vector3 }[] = [];
  const lamps: { u: { value: number }; at: number; dark?: boolean }[] = [];
  let zari: ReturnType<typeof createZari> | null = null, coreProto: THREE.Object3D | null = null, disposed = false;
  let screen: ReturnType<typeof codeScreen> | null = null;
  const cores: THREE.Object3D[] = [];

  const lamp = (at: number, dark = false) => { const u = { value: still ? 1 : 0 }; lamps.push({ u, at, dark }); return u; };

  function dress(root: THREE.Object3D, name: string, light: THREE.Texture, floor: number) {
    const uOn = lamp(floor < 0 ? 0.1 : 0.35 + floor * 0.16), uBuild = PARTS.includes(name) ? buildT : builtT;
    const glow = (gain: number, flick: number) => new THREE.ShaderMaterial({ vertexShader: G.glowVert, fragmentShader: G.glowFrag, side: THREE.DoubleSide, uniforms: { ...shared, uOn, uBuild, uGain: { value: gain }, uFlick: { value: flick } } });
    const pics: THREE.Mesh[] = [];
    root.traverse((o) => {
      if (o.name.startsWith("hot_")) { markers.push({ id: o.name.slice(4), floor: floor + 1, p: o.getWorldPosition(new THREE.Vector3()) }); return; }
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      if (/_(glow|live)_/.test(m.parent!.name)) m.name = m.parent!.name; // a mesh with several materials arrives as a group of parts with other names
      if (m.name.startsWith("pic_")) pics.push(m);
      else if (m.name.includes("_live_")) {
        if (m.name.endsWith("glass")) m.material = new THREE.MeshStandardMaterial({ color: "#bfe6ff", transparent: true, opacity: 0.09, roughness: 0.05, metalness: 0.4, envMapIntensity: 1.6, depthWrite: false, side: THREE.DoubleSide });
        else { m.material = new THREE.MeshStandardMaterial({ vertexColors: true, metalness: 1, roughness: 0.24, envMapIntensity: m.name.endsWith("steel") ? 0.5 : 1.15 }); }
      } else if (m.name === "signs_glow_win") { const g = glow(1.32, 0); g.uniforms.uFog = { value: 0.002 }; m.material = g; } // the name: haze must not grey it
      else if (m.name.includes("_glow_")) m.material = m.name.endsWith("neon") ? glow(2.6, 0.5) : glow(name === "rim" ? 1.5 : 0.95, 0);
      else m.material = new THREE.ShaderMaterial({ vertexShader: G.matteVert, fragmentShader: G.matteFrag, side: THREE.DoubleSide, uniforms: { ...shared, uOn, uBuild, uL: { value: light }, uGain: { value: name === "rim" ? 1.5 : 1 } } });
      if (PARTS.includes(name) && !m.name.startsWith("pic_") && !m.name.includes("_live_")) movers.push(m);
    });
    if (name === "signs") boards.push(...pics);
    for (const m of pics) {
      const id = m.name.slice(4);
      const ad = (map: THREE.Texture, gain: number, lines: number) => { m.material = new THREE.ShaderMaterial({ vertexShader: G.adVert, fragmentShader: G.adFrag, side: THREE.DoubleSide, uniforms: { ...shared, uOn, uMap: { value: map }, uGain: { value: gain }, uSeed: { value: (id.charCodeAt(id.length - 1) % 9) / 9 + 0.05 }, uLines: { value: lines } } }); };
      const poster = posterTexture(id);
      if (poster && id === "ad4") { ad(poster, 2, 0); (m.material as THREE.ShaderMaterial).uniforms.uSeed.value = -1; } // a photograph: no scan lines, no glitch
      else if (poster) ad(poster, 2.2, id.startsWith("ad") ? 420 : 160);
      else if (id === "monitor") { screen = codeScreen(CODE); ad(screen.t, 1.15, 260); }
      else if (id === "laptop") ad(plainScreen("#1c86d1", "#ffffff", "B.Tech\nCS & AI"), 1, 160);
      else if (id === "stage") ad(plainScreen("#ffe11a", "#0a0f13", "Startup\nPitchfest"), 1, 160);
      else if (id === "school-medal") {
        const t = texL.load(on.textures[id]); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8;
        m.material = new THREE.MeshStandardMaterial({ map: t, metalness: 0.45, roughness: 0.34, emissive: "#ffffff", emissiveMap: t, emissiveIntensity: 0.55, envMapIntensity: 0.9 });
      } else if (on.textures[id]) {
        const t = texL.load(on.textures[id], (t) => {
          // Fill the frame without stretching the certificate.
          const img = t.image as HTMLImageElement, k = img.width / img.height / 1.4;
          if (k > 1) { t.repeat.x = 1 / k; t.offset.x = (1 - 1 / k) / 2; } else { t.repeat.y = k; t.offset.y = (1 - k) / 2; }
        });
        t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8;
        // Lit by the lamp on its frame: warm at the top, falling off below.
        const uv = m.geometry.attributes.uv, c = new Float32Array(uv.count * 3);
        for (let i = 0; i < uv.count; i++) { const k = 0.3 + 0.62 * uv.getY(i); c.set([k, k * 0.93, k * 0.82], i * 3); }
        m.geometry.setAttribute("color", new THREE.BufferAttribute(c, 3));
        m.material = new THREE.MeshBasicMaterial({ map: t, vertexColors: true });
      }
    }
    scene.add(root);
  }

  const bake = async (name: string, floor: number) => {
    const [g, light] = await Promise.all([gltf.loadAsync(`/world/${name}.glb`), texL.loadAsync(`/world/${name}${small ? "-s" : ""}.webp`)]);
    if (disposed) return;
    light.flipY = false; light.anisotropy = 8;
    g.scene.updateMatrixWorld(true);
    dress(g.scene, name, light, floor);
  };

  // The skyline: two layers rendered in Blender from the roof's viewpoint, hung on curved walls around it (art/skyline.py).
  const EYE = new THREE.Vector3(-3, 11.5, 33), U = 1.25, V0 = -0.3, V1 = 0.56;
  const plate = async (name: string, radius: number, order: number) => {
    const t = await texL.loadAsync(`/world/sky_${name}${small ? "-s" : ""}.webp`);
    if (disposed) return;
    t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const g = new THREE.PlaneGeometry(1, 1, 64, 1), q = g.attributes.position;
    for (let i = 0; i < q.count; i++) { const a = q.getX(i) * 2 * U; q.setXYZ(i, EYE.x + radius * Math.sin(a), EYE.y + radius * mix(V0, V1, q.getY(i) + 0.5), EYE.z - radius * Math.cos(a)); }
    const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ vertexShader: G.planeVert, fragmentShader: G.skylineFrag, uniforms: { ...shared, uMap: { value: t }, uSize: { value: new THREE.Vector2(t.image.width, t.image.height) } }, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
    o.frustumCulled = false; o.renderOrder = order; scene.add(o);
  };

  (async () => {
    // The first view first, then the floors below it.
    const first: [string, number][] = [["rim", -1], ["signs", -1], ["L0", 0], ["P0", 0], ["L1", 1], ["L2", 2]];
    const rest: [string, number][] = [["L3", 3], ["L4", 4], ["P1", 1], ["P2", 2], ["P3", 3], ["P4", 4]];
    let done = 0;
    const step = <T,>(p: Promise<T>) => p.then((r) => { on.onProgress(++done / (first.length + 3)); return r; });
    const z = step(gltf.loadAsync("/world/zari.glb"));
    await document.fonts.load("700 40px " + (getComputedStyle(document.documentElement).getPropertyValue("--f-display").split(",")[0] || "sans-serif")).catch(() => {});
    await Promise.all([step(plate("far", 190, -2)), step(plate("mid", 104, -1)), ...first.map(([n, f]) => step(bake(n, f)))]);
    const zg = await z;
    if (disposed) return;
    const body = zg.scene.getObjectByName("zari")!;
    coreProto = zg.scene.getObjectByName("core")!;
    scene.add(body);
    zari = createZari(body);
    placeCores();
    S.ready = true;
    readyAt = powerAt = clock;
    if (document.documentElement.dataset.intro === "on" && !still && scrollY < 40) { // reloaded halfway down: no opening
      buildT.value = 0; powerAt = clock + 1e6;
      build = createBuild(scene, movers, boards, buildT, { body: zg.scene.getObjectByName("bot_skin") as THREE.Mesh, lit: zg.scene.getObjectByName("botlit_botglow") as THREE.Mesh });
      for (const e of SKIP) addEventListener(e, skip, { passive: true });
      gesture("point");
    }
    on.onReady();
    if (!build) on.onBuilt();
    for (const [n, f] of rest) await bake(n, f);
  })().catch((e) => { console.error("World failed to load", e); on.onProgress(-1); });

  // ---------- live extras ----------
  const add = (o: THREE.Object3D) => (scene.add(o), o);
  // Rain
  const RAIN = small ? 700 : 1700;
  const rg = new THREE.InstancedBufferGeometry();
  rg.setAttribute("position", new THREE.Float32BufferAttribute([0, 0, 0, 0, 1, 0], 3));
  rg.setAttribute("seed", new THREE.InstancedBufferAttribute(Float32Array.from({ length: RAIN * 4 }, () => Math.random()), 4));
  rg.instanceCount = RAIN;
  const camU = { value: new THREE.Vector3() }, rainA = { value: 0.42 };
  const rain = new THREE.LineSegments(rg, new THREE.ShaderMaterial({ vertexShader: G.rainVert, fragmentShader: G.rainFrag, uniforms: { uT: T, uCam: camU, uA: rainA }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  rain.frustumCulled = false; rain.visible = !still; add(rain);

  // Traffic: streams of light between the towers
  const CARS = small ? 24 : 54;
  const cars = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial(), CARS);
  const lanes = Array.from({ length: CARS }, (_, i) => { const l = i % 6; return { r: [72, 76, 82, 88, 94, 98][l], y: [7, 11.5, 18, 24, 32, 41][l] + Math.random() * 1.2, a: Math.random() * 6.28, v: (l % 2 ? 1 : -1) * (5 + Math.random() * 4) }; });
  lanes.forEach((l, i) => cars.setColorAt(i, new THREE.Color(l.v > 0 ? "#ff3a4e" : "#dff1ff").multiplyScalar(2.4)));
  cars.frustumCulled = false; add(cars);

  // The core: a hologram down the middle of the atrium, with a slot for each collected data core
  const holoU = (c: string) => ({ uT: T, uOn: lamp(0.9, true), uC: { value: new THREE.Color(c) } });
  const holo = (c: string) => new THREE.ShaderMaterial({ vertexShader: G.holoVert, fragmentShader: G.holoFrag, uniforms: holoU(c), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const heart = new THREE.Group(); heart.position.y = -H * 5 + 1.2; scene.add(heart);
  const hoops = [2.1, 1.65, 1.2].map((r, i) => { const m = new THREE.Mesh(new THREE.TorusGeometry(r, 0.05, 8, 72), holo(ACCENT[i])); heart.add(m); return m; });
  const slots = [0, 1, 2, 3, 4].map((i) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.1, 6), holo("#ffe11a")); m.position.set(Math.cos(i * 1.257) * 0.62, 0, Math.sin(i * 1.257) * 0.62); heart.add(m); return m; });
  const beamMat = new THREE.ShaderMaterial({ vertexShader: G.beamVert, fragmentShader: G.beamFrag, uniforms: { uC: { value: new THREE.Color("#2ea8ff") }, uA: { value: 0.16 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(3.4, 1.4, 40, 40, 1, true), beamMat); beam.position.y = -H * 5 + 20; beam.scale.y = -1; scene.add(beam);

  // The ring over the museum wears the colour of Zari's mood
  const ringU = { uT: T, uOn: lamp(0, true), uC: { value: new THREE.Color(MOOD.calm) } }, ringTo = new THREE.Color();
  const ring = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShaderMaterial({ vertexShader: G.planeVert, fragmentShader: G.ringFrag, uniforms: ringU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  ring.position.set(-1.4, 18.6, -31.5); scene.add(ring);

  // Wet floor at the bottom: a dimmed mirror
  const mirror = new Reflector(new THREE.PlaneGeometry(22, 22), { textureWidth: small ? 256 : 640, textureHeight: small ? 256 : 640, color: 0x5d7480, clipBias: 0.01 });
  mirror.rotation.x = -Math.PI / 2; mirror.position.y = -H * 5 - 0.03; scene.add(mirror);
  const dark = new THREE.Mesh(new THREE.PlaneGeometry(22, 22), new THREE.MeshBasicMaterial({ color: "#071018", transparent: true, opacity: 0.55 })); dark.rotation.x = -Math.PI / 2; dark.position.y = -H * 5 - 0.02; scene.add(dark);

  // Lit names over the doorways
  ["About", "Work", "Skills", "Awards", "Contact"].forEach((name, i) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 0.5), new THREE.MeshBasicMaterial({ map: signTexture(name, ACCENT[i]), transparent: true }));
    const a = (i * Math.PI) / 2, d = half(i) - 1.07;
    m.position.set(Math.sin(a) * d, -H * (i + 1) + H - 1.17, -Math.cos(a) * d); m.rotation.y = -a; scene.add(m);
    lamps.push({ u: { set value(v: number) { (m.material as THREE.MeshBasicMaterial).color.setScalar(v * 1.5); }, get value() { return 1; } }, at: 0.4 + i * 0.16 });
  });

  // One data core hidden per floor
  const CORE_AT = [[4.55, 4.35, 3.0], [-4.6, 4.3, 0.35], [2.55, 3.35, 1.42], [4.5, 3.9, 0.35], [3.9, 3.6, 0.4]];
  function placeCores() {
    CORE_AT.forEach(([x, d, y], i) => {
      const c = coreProto!.clone(); const a = (i * Math.PI) / 2, s = half(i) + d;
      c.position.set(Math.sin(a) * s + Math.cos(a) * x, -H * (i + 1) + y, -Math.cos(a) * s + Math.sin(a) * x);
      c.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const q = m.material as THREE.MeshStandardMaterial; if (q.name === "skin") q.aoMap = q.roughnessMap; if (q.name === "coreglow") m.material = new THREE.MeshBasicMaterial({ color: new THREE.Color("#ffe11a").multiplyScalar(1.8) }); });
      scene.add(c); cores.push(c);
      markers.push({ id: `core-${i}`, floor: i + 1, p: c.position });
    });
  }

  // ---------- picture ----------
  const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: small ? 0 : 4 });
  const composer = new EffectComposer(renderer, rt);
  composer.addPass(new RenderPass(scene, cam));
  const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.3, 0.6, 1.9);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass(new THREE.ShaderMaterial({ vertexShader: G.planeVert, fragmentShader: G.gradeFrag, uniforms: { tDiffuse: { value: null }, uT: still ? { value: 0 } : T } }));
  grade.material.uniforms.uT = still ? { value: 0 } : T;
  composer.addPass(grade);

  let W = 0, Hh = 0;
  const resize = () => {
    W = innerWidth; Hh = innerHeight;
    renderer.setPixelRatio(dpr); renderer.setSize(W, Hh, false);
    composer.setPixelRatio(dpr); composer.setSize(W, Hh);
    bloom.resolution.set(W / 2, Hh / 2);
    cam.aspect = W / Hh; cam.updateProjectionMatrix();
  };
  resize();
  addEventListener("resize", resize);
  const ptr = { x: 0, y: 0 };
  const onPtr = (e: PointerEvent) => { ptr.x = (e.clientX / W) * 2 - 1; ptr.y = -((e.clientY / Hh) * 2 - 1); ptrAt = performance.now(); };
  addEventListener("pointermove", onPtr, { passive: true });

  // ---------- frame ----------
  let floor = S.floor, vel = 0, panel = S.panel, drift = 0, last = performance.now(), raf = 0;
  let slow = 0, seen = 0;
  const pos = new THREE.Vector3(), tgt = new THREE.Vector3(), focus = new THREE.Vector3(), f = new THREE.Vector3(), r = new THREE.Vector3(), u = new THREE.Vector3(), v = new THREE.Vector3(), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), Sc = new THREE.Vector3();
  let focusK = 0;
  // Zari's flight: place and speed in camera space (x across, y up, z ahead), and how he tilts
  const q3 = new THREE.Vector3(), qv = new THREE.Vector3(), want3 = new THREE.Vector3(), a3 = new THREE.Vector3(), up1 = new THREE.Vector3();
  let fly = 0, bank = 0, tip = 0, face = 0, close = 0, goal = S.floor, landedAt = 0, ready2 = false, ptrAt = -1e9;
  const moved = (now: number) => now - ptrAt < 3500;
  const jetA = { value: 0.3 }, jet = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.3, 0.9, 20, 1, true).translate(0, -0.45, 0), new THREE.ShaderMaterial({ vertexShader: G.beamVert, fragmentShader: G.beamFrag, uniforms: { uC: ringU.uC, uA: jetA }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
  scene.add(jet);

  function frame(now: number) {
    raf = requestAnimationFrame(frame);
    if (document.hidden) { last = now; return; }
    const dt = Math.min(0.05, (now - last) / 1000), real = now - last; last = now; clock += dt; T.value = clock;

    // Power-up: the building lights floor by floor from the roof down.
    if (S.ready && !still) {
      if (build) { buildT.value += dt * rate; if (buildT.value > LIGHTS_ON && powerAt > clock) powerAt = clock; }
      const k = clock - powerAt, work = build ? 0.42 : 0; // dim work lights while the crew is busy
      power.value = Math.max(work, Math.min(1, k / 1.1));
      for (const l of lamps) { const q = Math.max(0, Math.min(1, (k - 0.3 - l.at * 1.5) / 0.35)); l.u.value = Math.max(l.dark ? 0 : work, q < 1 && q > 0 ? q * (Math.sin(k * 60) > -0.3 ? 1 : 0.35) : q); }
    } else if (S.ready) for (const l of lamps) l.u.value = 1;

    // Camera
    const before = floor;
    if (still) floor = S.floor;
    else { const d = S.floor - floor; vel += (d * 16 - vel * 8) * dt; floor += vel * dt; }
    const travel = (floor - before) / Math.max(dt, 0.001);
    panel += (S.panel - panel) * (still ? 1 : 1 - Math.exp(-dt * 5));
    drift += (S.drift - drift) * (still ? 1 : 1 - Math.exp(-dt * 4));
    const fl = Math.max(0, Math.min(5, floor)), i0 = Math.min(4, Math.floor(fl)), k = ease(fl - i0), A = STOPS[i0], B = STOPS[i0 + 1];
    const portrait = W < 800;
    const a = mix(A.a, B.a, k), read = portrait ? 0 : THREE.MathUtils.clamp((panel - 0.34) / 0.16, 0, 1), // 1 on a room page, where half the screen is text
      rr = mix(A.r, B.r, k) - (portrait && fl > 0.5 ? 1.6 : 0) - read * 3.4, roof = Math.max(0, 1 - fl);
    const intro = still ? 0 : Math.pow(Math.max(0, 1 - (clock - readyAt) / (build ? 5.5 : 3.2)), 3) * (S.ready ? 1 : 0) + (S.ready ? 0 : 1);
    const pan = (drift - 0.5) * 2.2 * (1 - roof);
    f.set(Math.sin(a), 0, -Math.cos(a)); r.set(Math.cos(a), 0, Math.sin(a));
    pos.copy(f).multiplyScalar(rr - intro * 5 * roof).addScaledVector(r, pan * 0.9 + mix(-3, 0, 1 - roof)); pos.y = mix(A.y, B.y, k) + intro * 9 * roof;
    tgt.copy(f).multiplyScalar(mix(A.tr, B.tr, k)).addScaledVector(r, pan * 0.35); tgt.y = mix(A.ty, B.ty, k);
    const m = S.focus && markers.find((q) => q.id === S.focus);
    focusK += ((m && Math.abs(floor - m.floor) < 0.3 ? 1 : 0) - focusK) * (1 - Math.exp(-dt * 3));
    if (m) focus.lerp(m.p, focus.lengthSq() ? 1 - Math.exp(-dt * 4) : 1);
    if (focusK > 0.001) { tgt.lerp(focus, focusK * 0.5); pos.lerp(focus, focusK * 0.13); }
    if (!still && !small) { pos.addScaledVector(r, ptr.x * mix(0.35, 1.1, roof)); pos.y += ptr.y * mix(0.2, 0.6, roof); }
    cam.position.copy(pos); cam.up.set(0, 1, 0); cam.lookAt(tgt);
    cam.fov = portrait ? (roof > 0.5 ? 74 : 70) : 60;
    // Slide the picture so the room stays centred in the part of the screen the panel leaves free.
    if (portrait) cam.setViewOffset(W, Hh, 0, panel * Hh * 0.5, W, Hh); else cam.setViewOffset(W, Hh, panel * W * 0.5 - (1 - roof) * (W < 1100 ? 30 : 74), 0, W, Hh);
    cam.updateMatrixWorld();

    // Zari. He is flown in the camera's space, so he leads the way between floors and never leaves the picture:
    // a small dip backwards, a dive ahead of the camera, a banked turn, a brake, and he settles facing the visitor.
    f.set(0, 0, -1).applyQuaternion(cam.quaternion); r.set(1, 0, 0).applyQuaternion(cam.quaternion); u.set(0, 1, 0).applyQuaternion(cam.quaternion);
    if (zari) {
      const z = zari.root, sc = mix(A.zs, B.zs, k) * (portrait ? 0.78 - roof * 0.2 : 1 - read * 0.1);
      const speed = still ? 0 : Math.min(1, Math.abs(travel) / 1.1), dir = Math.sign(travel), side = portrait ? 0.4 : 1;
      if (Math.abs(S.floor - goal) > 0.5 && !still && ready2) { qv.y += Math.sign(S.floor - goal) * 1.5; qv.z -= 1.6; if (goal < 0.5 && S.panel > 0.3 && !portrait) qv.x -= 22; } // the dip; leaving the roof, he darts clear of the opening page
      goal = S.floor;
      fly += (THREE.MathUtils.smoothstep(speed, 0.12, 0.75) - fly) * (still ? 1 : 1 - Math.exp(-dt * (speed > 0.12 ? 7 : 4)));
      const was = S.flying; S.flying = !still && (fly > 0.22 || Math.abs(S.floor - floor) > (location.pathname === "/" ? 0.3 : 0.12));
      if (was && !S.flying && S.ready && !build && fl > 0.5) { gesture("point"); landedAt = clock; }
      const talk = S.talking && !S.flying ? 1 : 0; close += (talk - close) * (1 - Math.exp(-dt * 2.4));
      const zx = portrait ? mix(1.05, -0.95, 1 - roof) : mix(A.zx * Math.min(1, W / Hh / 1.7), B.zx, k) - read * 0.12;
      const zy = mix(A.zy, B.zy, k) * (portrait ? 0.92 - roof * 0.5 : 1);
      want3.set(
        zx * (1 - close * 0.05) + side * fly * (1.15 - zx * 0.35) + (still ? 0 : Math.sin(clock * 0.8) * 0.05 + Math.sin(clock * 0.31) * 0.05),
        zy - fly * dir * 0.75 + fly * 0.5 + close * 0.06 + (still ? 0 : Math.sin(clock * 1.35) * 0.045) - intro * 6,
        mix(A.zd, B.zd, k) + fly * 2.6 - close * 0.35);
      if (!ready2 || still) { q3.copy(want3); qv.set(0, 0, 0); ready2 = S.ready; }
      else for (let n = 0; n < 2; n++) { const h = dt / 2; qv.addScaledVector(a3.subVectors(want3, q3).multiplyScalar(46).addScaledVector(qv, -9.6), h); q3.addScaledVector(qv, h); } // springs back with a slight overshoot
      z.position.copy(cam.position).addScaledVector(f, q3.z).addScaledVector(r, q3.x).addScaledVector(u, q3.y);
      z.scale.setScalar(sc);
      // Faces the visitor; in flight he turns towards where he is going.
      const yaw = Math.atan2(cam.position.x - z.position.x, cam.position.z - z.position.z) - zx * 0.06 + fly * 1.15 * (dir || 1);
      const turnBy = Math.atan2(Math.sin(yaw - face), Math.cos(yaw - face)) * (still ? 1 : 1 - Math.exp(-dt * 6)); face += turnBy; z.rotation.y = face;
      bank += (THREE.MathUtils.clamp(qv.x * -0.16 - fly * dir * 0.34 - turnBy / Math.max(dt, 0.001) * 0.05, -0.55, 0.55) - bank) * (1 - Math.exp(-dt * 6));
      tip += (THREE.MathUtils.clamp(fly * 0.26 - qv.z * 0.05, -0.35, 0.4) - tip) * (1 - Math.exp(-dt * 6));

      // Where he looks: ahead while flying, at the piece he has just reached, at you while he talks (with a glance back at
      // the piece now and then), and at the pointer or around the room when nothing is going on.
      const near = m || (fl > 0.5 ? markers.find((q) => q.floor === Math.round(fl) && !q.id.startsWith("core-")) : undefined), since = clock - landedAt, beat = clock % 6.2;
      const thing = !!near && !S.flying && (S.gesture === "point" && performance.now() - S.gestureAt < 1100 || (talk ? beat > 5.4 : since > 3 && !moved(now) && beat > 4.4));
      if (S.flying) v.copy(z.position).addScaledVector(f, 6).addScaledVector(r, 3 * (dir || 1)).addScaledVector(u, -2 * dir);
      else if (thing) v.copy(near!.p);
      else if (talk || !moved(now) || portrait) v.copy(cam.position);
      else v.set(ptr.x, ptr.y, 0.5).unproject(cam).sub(cam.position).normalize().multiplyScalar(3).add(cam.position);
      zari.update(clock, dt, v, near ? near.p : null, fly, bank, tip);
      jet.position.copy(z.position).addScaledVector(up1.set(0, 1, 0).applyQuaternion(z.quaternion), -0.25 * sc); jet.quaternion.copy(z.quaternion);
      jet.scale.set(sc, sc * (0.55 + fly * 1.5 + Math.min(0.5, qv.length() * 0.12) + (still ? 0 : Math.sin(clock * 31) * 0.04)), sc); jetA.value = 0.34 + fly * 0.5;

      key.position.copy(z.position).addScaledVector(r, -3).addScaledVector(u, 4).addScaledVector(f, -5); key.target.position.copy(z.position);
      rim.position.copy(z.position).addScaledVector(r, 4).addScaledVector(u, 3).addScaledVector(f, 5); rim.target.position.copy(z.position);
      side3.position.copy(z.position).addScaledVector(r, -5).addScaledVector(f, 3); side3.target.position.copy(z.position);
      rim.color.set(ACCENT[Math.max(0, Math.round(fl) - 1)]);
    }

    ringU.uC.value.lerp(ringTo.set(MOOD[S.mood]), 1 - Math.exp(-dt * 6));
    if (build) { if (buildT.value > DONE) built(); else build.frame(cam, W, Hh); }
    camU.value.copy(cam.position); rainA.value = mix(0.13, 0.42, roof);
    for (let i = 0; i < CARS; i++) {
      const l = lanes[i], an = l.a + (still ? 0 : (clock * l.v) / l.r);
      v.set(Math.cos(an) * l.r, l.y, Math.sin(an) * l.r * 0.9 - 22); Q.setFromEuler(E.set(0, -an, 0)); Sc.set(0.12, 0.09, 0.9).multiplyScalar(v.z > 0 ? 0 : 1); // never past the camera
      cars.setMatrixAt(i, M.compose(v, Q, Sc));
    }
    cars.instanceMatrix.needsUpdate = true;
    const full = S.cores.every(Boolean);
    hoops.forEach((h, i) => h.rotation.set(1.57 + Math.sin(clock * 0.4 + i) * 0.35, clock * (0.3 + i * 0.12) * (i % 2 ? -1 : 1) * (full ? 3 : 1), 0));
    slots.forEach((s, i) => { (s.material as THREE.ShaderMaterial).uniforms.uOn.value = S.cores[i] ? 2.4 : 0.22; s.position.y = Math.sin(clock * 1.4 + i) * 0.06; });
    heart.rotation.y = clock * 0.2; heart.visible = beam.visible = fl < 4.4; // on the ground floor the camera stands inside it
    beamMat.uniforms.uA.value = full ? 0.3 + 0.08 * Math.sin(clock * 3) : 0.05;
    cores.forEach((c, i) => { c.visible = !S.cores[i]; c.rotation.set(1.2, clock * 1.1, 0.2); });
    mirror.visible = dark.visible = fl > 0.35;
    // The mirror draws the scene again, so only use it where the floor is in view.
    if (small || fl < 3.4) mirror.visible = false;
    dark.material.opacity = mirror.visible ? 0.5 : 1;
    if (screen && Math.abs(fl - 3) < 0.6) screen.draw(clock);

    if (bloom.enabled) composer.render(); else renderer.render(scene, cam);

    // Report where things are on screen, for the page's markers and speech bubble.
    const out: Marker[] = [];
    const settled = Math.abs(floor - S.floor) < 0.06 && fl > 0.5;
    for (const q of markers) {
      if (q.floor !== Math.round(fl)) continue;
      v.copy(q.p).project(cam);
      out.push({ id: q.id, floor: q.floor, x: (v.x * 0.5 + 0.5) * W, y: (-v.y * 0.5 + 0.5) * Hh, show: settled && v.z < 1 && Math.abs(v.x) < 0.97 && Math.abs(v.y) < 0.95 });
    }
    if (zari) {
      const z = zari.root, sc = z.scale.x;
      v.copy(z.position).addScaledVector(u, 1.62 * sc).project(cam); const top = (-v.y * 0.5 + 0.5) * Hh, x = (v.x * 0.5 + 0.5) * W;
      v.copy(z.position).addScaledVector(u, -0.2 * sc).project(cam);
      on.onFrame(out, { x, y: top, h: (-v.y * 0.5 + 0.5) * Hh - top });
    }

    // Slow machine: drop sharpness first, then the glow.
    if (S.ready && !build && clock - powerAt > 5) {
      seen++; if (real > 30) slow++;
      if (seen > 120) {
        if (slow > 60) { if (dpr > 0.9) { dpr = Math.max(0.85, dpr * 0.75); resize(); } else bloom.enabled = false; }
        seen = slow = 0;
      }
    }
  }
  raf = requestAnimationFrame(frame); 

  return {
    stats: () => renderer.info,
    dispose() {
      disposed = true; cancelAnimationFrame(raf); build?.end(); for (const e of SKIP) removeEventListener(e, skip); removeEventListener("resize", resize); removeEventListener("pointermove", onPtr);
      scene.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose(); const mt = m.material as THREE.Material | undefined; mt?.dispose?.(); });
      composer.dispose(); renderer.dispose();
    },
  };
}

const CODE = ["// How Zari answers you", "export async function POST(req) {", "  const { messages } = await req.json();", "  const facts = everything(profile);", "", "  const reply = await gemini(messages, {", "    rule: 'Only use the facts.',", "    facts,", "  });", "", "  return speak(reply);", "}"];

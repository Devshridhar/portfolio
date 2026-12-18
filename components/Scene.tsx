"use client";
import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";
import * as THREE from "three";
import { Reflector } from "three/addons/objects/Reflector.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { reducedMotion } from "./bus";

// Each room is a stretch of one long hall; scrolling walks you down it.
const ROOM_Z: Record<string, number> = { "/": 0, "/about": -48, "/work": -96, "/skills": -144, "/records": -192, "/contact": -240 };
const WALK = 42; // how far a full page scroll carries the camera
const LED = new THREE.Color("#9ff0d6");
const COOL = new THREE.Color("#cfe8ff");

const holoVert = `varying vec3 vN; varying vec3 vV; varying vec3 vW;
void main(){ vec4 w = modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(normalMatrix*normal);
vV=normalize(-(viewMatrix*w).xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;
const holoFrag = `uniform float uT, uOn; uniform vec3 uC; varying vec3 vN; varying vec3 vV; varying vec3 vW;
void main(){ float f=pow(1.-abs(dot(vN,vV)),2.2); float scan=.55+.45*sin(vW.y*38.-uT*4.);
gl_FragColor=vec4(uC*(f*1.6+.08)*scan*uOn, (f*.9+.06)*uOn); }`;

const panelFrag = `uniform float uT, uOn, uSeed; uniform vec3 uC; varying vec2 vUv;
float h(float n){ return fract(sin(n)*43758.5453); }
void main(){ vec2 u=vUv; float edge=max(step(u.x,.012)+step(.988,u.x), step(u.y,.02)+step(.98,u.y));
float row=floor(u.y*14.); float len=.25+.65*h(row+uSeed); float bar=step(.08,u.x)*step(u.x,.08+len*(.6+.4*sin(uT*.7+row+uSeed)));
bar*=step(.3,fract(u.y*14.))*step(fract(u.y*14.),.62)*step(.15,u.y)*step(u.y,.9);
float head=step(.88,u.y)*step(.08,u.x)*step(u.x,.45);
float a=edge*.9+bar*.35+head*.6+.035; gl_FragColor=vec4(uC*a*uOn, a*uOn); }`;
const panelVert = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`;

const gridFrag = `uniform float uOn; varying vec3 vW;
void main(){ vec2 g=abs(fract(vW.xz/2.-.5)-.5)/fwidth(vW.xz/2.); float l=1.-min(min(g.x,g.y),1.);
float fade=exp(-abs(vW.x)*.06); gl_FragColor=vec4(vec3(.62,.94,.84), l*.22*fade*uOn); }`;
const gridVert = `varying vec3 vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`;

export default function Scene() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const path = usePathname();
  const pathRef = useRef(path);
  useEffect(() => { pathRef.current = path; }, [path]);

  useEffect(() => {
    const cv = canvas.current!;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: false, powerPreference: "high-performance" }); }
    catch { cv.style.display = "none"; return; }
    const still = reducedMotion();
    const dpr = Math.min(devicePixelRatio, 1.25);
    renderer.setPixelRatio(dpr);
    renderer.setSize(innerWidth, innerHeight);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#081114");
    scene.fog = new THREE.FogExp2("#081114", 0.026);
    const pm = new THREE.PMREMGenerator(renderer);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.35;

    const cam = new THREE.PerspectiveCamera(58, innerWidth / innerHeight, 0.1, 400);
    cam.position.set(0, 2.3, 9);

    // Everything that "powers on" during the boot: a material, its full brightness and where it sits.
    type Lamp = { set: (k: number) => void; z: number };
    const lamps: Lamp[] = [];
    const basicLamp = (mat: THREE.MeshBasicMaterial, color: THREE.Color, z: number) => {
      lamps.push({ z, set: (k) => mat.color.copy(color).multiplyScalar(k) });
    };
    const uniformLamp = (u: { value: number }, z: number) => lamps.push({ z, set: (k) => (u.value = k) });

    // Floor: a mirror, dimmed into polished stone, with a faint grid on top.
    const W = innerWidth * dpr * 0.5, H = innerHeight * dpr * 0.5;
    const mirror = new Reflector(new THREE.PlaneGeometry(120, 420), { textureWidth: W, textureHeight: H, color: 0x6f8c90, clipBias: 0.003 });
    mirror.rotation.x = -Math.PI / 2; mirror.position.z = -150;
    scene.add(mirror);
    const dim = new THREE.Mesh(new THREE.PlaneGeometry(120, 420), new THREE.MeshBasicMaterial({ color: "#081114", transparent: true, opacity: 0.78 }));
    dim.rotation.x = -Math.PI / 2; dim.position.set(0, 0.004, -150);
    scene.add(dim);
    const gridU = { uOn: { value: 0 } };
    const grid = new THREE.Mesh(new THREE.PlaneGeometry(120, 420),
      new THREE.ShaderMaterial({ uniforms: gridU, vertexShader: gridVert, fragmentShader: gridFrag, transparent: true, depthWrite: false }));
    grid.rotation.x = -Math.PI / 2; grid.position.set(0, 0.01, -150);
    scene.add(grid);
    uniformLamp(gridU.uOn, 0);

    // Light pillars down both sides, and ceiling strips above the aisle.
    const pillarGeo = new THREE.BoxGeometry(0.12, 7, 0.12);
    const capGeo = new THREE.BoxGeometry(0.9, 0.05, 0.9);
    const frameMat = new THREE.MeshStandardMaterial({ color: "#1b2a2e", metalness: 0.8, roughness: 0.35 });
    for (let z = 6; z > -300; z -= 9) {
      for (const x of [-8, 8]) {
        const m = new THREE.MeshBasicMaterial({ color: 0x000000 });
        const p = new THREE.Mesh(pillarGeo, m); p.position.set(x, 3.5, z); scene.add(p);
        const cap = new THREE.Mesh(capGeo, frameMat); cap.position.set(x, 0.03, z); scene.add(cap);
        basicLamp(m, COOL.clone().multiplyScalar(2.2), z);
      }
      const sm = new THREE.MeshBasicMaterial({ color: 0x000000 });
      const strip = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.04, 0.5), sm);
      strip.position.set(0, 8.2, z - 4.5); scene.add(strip);
      basicLamp(sm, COOL.clone().multiplyScalar(1.4), z);
    }

    // Podiums carrying slowly turning holograms: the museum's exhibits.
    const podGeo = new THREE.CylinderGeometry(1.05, 1.2, 1.1, 48);
    const podMat = new THREE.MeshPhysicalMaterial({ color: "#e9f1f2", roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.1 });
    const ringGeo = new THREE.TorusGeometry(1.08, 0.025, 8, 80);
    const shapes = [
      new THREE.IcosahedronGeometry(0.85, 1), new THREE.TorusKnotGeometry(0.55, 0.17, 160, 16),
      new THREE.OctahedronGeometry(0.9, 0), new THREE.TorusGeometry(0.65, 0.22, 24, 64), new THREE.DodecahedronGeometry(0.8, 0),
    ];
    const holos: { mesh: THREE.Object3D; spin: number; y: number }[] = [];
    const holoUs: { value: number }[] = [];
    let n = 0;
    for (let z = -4; z > -290; z -= 15, n++) {
      const x = n % 2 ? 4.6 : -4.6;
      const pod = new THREE.Mesh(podGeo, podMat); pod.position.set(x, 0.55, z); scene.add(pod);
      const rm = new THREE.MeshBasicMaterial({ color: 0x000000 });
      const ring = new THREE.Mesh(ringGeo, rm); ring.rotation.x = Math.PI / 2; ring.position.set(x, 1.11, z); scene.add(ring);
      basicLamp(rm, LED.clone().multiplyScalar(3), z);
      const u = { uT: { value: 0 }, uOn: { value: 0 }, uC: { value: (n % 3 ? LED : COOL).clone() } };
      const geo = shapes[n % shapes.length];
      const g = new THREE.Group();
      g.add(new THREE.Mesh(geo, new THREE.ShaderMaterial({ uniforms: u, vertexShader: holoVert, fragmentShader: holoFrag,
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })));
      const em = new THREE.LineBasicMaterial({ color: 0x000000, transparent: true, blending: THREE.AdditiveBlending });
      g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, 25), em));
      basicLamp(em as unknown as THREE.MeshBasicMaterial, LED.clone().multiplyScalar(0.8), z);
      g.position.set(x, 2.5, z); scene.add(g);
      holos.push({ mesh: g, spin: 0.25 + (n % 4) * 0.08, y: 2.5 });
      holoUs.push(u.uT); uniformLamp(u.uOn, z);
      // a soft pool of light under each exhibit
      const glow = new THREE.PointLight(LED, 0, 9, 1.6); glow.position.set(x, 3.6, z); scene.add(glow);
      lamps.push({ z, set: (k) => (glow.intensity = k * 6) });
    }

    // Floating data panels.
    const panelGeo = new THREE.PlaneGeometry(2.6, 1.5);
    const panels: { mesh: THREE.Mesh; base: THREE.Vector3; ph: number }[] = [];
    const panelUs: { value: number }[] = [];
    for (let i = 0; i < 26; i++) {
      const z = 2 - i * 11.5 - Math.random() * 5;
      const side = i % 2 ? 1 : -1;
      const u = { uT: { value: 0 }, uOn: { value: 0 }, uSeed: { value: i * 7.3 }, uC: { value: (i % 3 ? COOL : LED).clone() } };
      const m = new THREE.Mesh(panelGeo, new THREE.ShaderMaterial({ uniforms: u, vertexShader: panelVert, fragmentShader: panelFrag,
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      const base = new THREE.Vector3(side * (6.2 + Math.random() * 1.6), 3.4 + Math.random() * 2.6, z);
      m.position.copy(base); m.rotation.y = -side * (0.5 + Math.random() * 0.35);
      scene.add(m); panels.push({ mesh: m, base, ph: Math.random() * 6 });
      panelUs.push(u.uT); uniformLamp(u.uOn, z);
    }

    // The far end: a great ring of light to walk toward.
    const portalMat = new THREE.MeshBasicMaterial({ color: 0x000000 });
    const portal = new THREE.Mesh(new THREE.TorusGeometry(9, 0.09, 12, 160), portalMat);
    portal.position.set(0, 8, -305); scene.add(portal);
    basicLamp(portalMat, COOL.clone().multiplyScalar(3), -60);

    // Dust in the air.
    const dustN = 1800, pos = new Float32Array(dustN * 3);
    for (let i = 0; i < dustN; i++) { pos[i * 3] = (Math.random() - 0.5) * 30; pos[i * 3 + 1] = Math.random() * 9; pos[i * 3 + 2] = 10 - Math.random() * 310; }
    const dustGeo = new THREE.BufferGeometry(); dustGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const dustMat = new THREE.PointsMaterial({ color: "#bfe9ff", size: 0.035, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const dust = new THREE.Points(dustGeo, dustMat); scene.add(dust);
    lamps.push({ z: 0, set: (k) => (dustMat.opacity = 0.55 * k) });


    // Boot: lights come on down the hall, nearest first.
    let boot = 0, booting = false;
    const startBoot = () => { booting = true; };
    window.addEventListener("hall:boot", startBoot);
    const applyBoot = () => {
      const reach = boot * 330;
      for (const l of lamps) l.set(THREE.MathUtils.clamp((reach - (8 - l.z)) / 14, 0, 1));
    };
    applyBoot();

    const mouse = { x: 0, y: 0, sx: 0, sy: 0 };
    const onMove = (e: PointerEvent) => { mouse.x = e.clientX / innerWidth - 0.5; mouse.y = e.clientY / innerHeight - 0.5; };
    const onResize = () => {
      cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix();
      renderer.setSize(innerWidth, innerHeight);
    };
    addEventListener("pointermove", onMove); addEventListener("resize", onResize);

    const clock = new THREE.Clock();
    let raf = 0, camZ = 9;
    const frame = () => {
      raf = requestAnimationFrame(frame);
      if (document.hidden) return;
      const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
      if (booting && boot < 1) { boot = Math.min(1, boot + dt * (still ? 10 : 0.45)); applyBoot(); }

      const max = document.documentElement.scrollHeight - innerHeight;
      const prog = max > 0 ? scrollY / max : 0;
      const target = (ROOM_Z[pathRef.current] ?? 0) - prog * WALK + 9;
      camZ += (target - camZ) * (still ? 1 : Math.min(1, dt * 2.2));
      mouse.sx += (mouse.x - mouse.sx) * dt * 3; mouse.sy += (mouse.y - mouse.sy) * dt * 3;
      cam.position.set(mouse.sx * 1.4, 2.3 - mouse.sy * 0.6 + (1 - boot) * 1.2, camZ);
      cam.lookAt(mouse.sx * 3, 2.1 - mouse.sy * 0.8, camZ - 20);

      const st = still ? 0 : t;
      holos.forEach((h, i) => { h.mesh.rotation.y = st * h.spin; h.mesh.rotation.x = Math.sin(st * 0.4 + i) * 0.25; h.mesh.position.y = h.y + Math.sin(st * 0.9 + i) * 0.12; });
      holoUs.forEach((u) => (u.value = st));
      panels.forEach((p, i) => { p.mesh.position.y = p.base.y + Math.sin(st * 0.5 + p.ph) * 0.18; panelUs[i].value = st; });
      dust.position.y = (st * 0.05) % 1;
      portal.rotation.z = st * 0.05;
      renderer.render(scene, cam);
    };
    frame();

    return () => {
      cancelAnimationFrame(raf);
      removeEventListener("pointermove", onMove); removeEventListener("resize", onResize);
      window.removeEventListener("hall:boot", startBoot);
      renderer.dispose(); pm.dispose();
    };
  }, []);

  return <canvas ref={canvas} className="hall" aria-hidden="true" />;
}

// Zari's body language: poses each joint every frame and draws the face.
import * as THREE from "three";
import { S, reducedMotion } from "./state";

const LED: Record<string, string> = { calm: "#7fd6ff", happy: "#7fd6ff", think: "#ffe11a", alert: "#ff4560" };

export function createZari(root: THREE.Object3D) {
  const j = (n: string) => root.getObjectByName(n)!;
  const J = { body: j("body"), head: j("head"), aL: j("armL"), aR: j("armR"), fL: j("foreL"), fR: j("foreR"), hR: j("handR"), lL: j("legL"), lR: j("legR"), sL: j("shinL"), sR: j("shinR"), disc: j("disc") };
  const baseY = J.body.position.y;
  const cv = document.createElement("canvas"); cv.width = 320; cv.height = 208;
  const g = cv.getContext("2d")!, tex = new THREE.CanvasTexture(cv);
  tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace;
  const led = new THREE.Color(LED.calm), want = new THREE.Color();
  const glows: THREE.MeshBasicMaterial[] = [];
  const glowMat = new THREE.MeshBasicMaterial({ color: led }); glows.push(glowMat);
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const n = (m.material as THREE.Material).name;
    if (n === "face") m.material = new THREE.MeshBasicMaterial({ map: tex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
    else if (n === "glow") m.material = glowMat;
    else (m.material as THREE.MeshStandardMaterial).envMapIntensity = n === "visor" ? 0.7 : 1;
  });

  let blink = 2, gx = 0, gy = 0, mouth = 0, lift = 0, think = 0;
  const p = { az: 0.28, fz: 0.15, ax: 0, lz: -0.28, lx: 0, flx: 0, tilt: 0 };
  const go = (k: keyof typeof p, v: number, dt: number, s = 9) => { p[k] += (v - p[k]) * (1 - Math.exp(-dt * s)); };

  function drawFace(t: number) {
    const { mood, talking } = S;
    g.clearRect(0, 0, 320, 208);
    g.fillStyle = g.strokeStyle = "#" + led.getHexString();
    g.lineCap = "round"; g.lineJoin = "round"; g.lineWidth = 13;
    const open = blink < 0.12 ? Math.abs(blink - 0.06) / 0.06 : 1;
    const ex = gx * 14, ey = gy * -9 - (mood === "think" ? 13 : 0);
    for (const s of [-1, 1]) {
      const x = 160 + s * 66 + ex, y = 80 + ey;
      if (mood === "happy" && !talking) { g.beginPath(); g.arc(x, y + 14, 22, Math.PI * 1.12, Math.PI * 1.88); g.stroke(); }
      else { const h = Math.max(5, 58 * open); g.beginPath(); g.roundRect(x - 17, y - h / 2, 34, h, Math.min(17, h / 2)); g.fill(); }
    }
    const mx = 160 + ex * 0.6, my = 146 + ey * 0.3;
    g.beginPath();
    if (talking) {
      const h = 7 + mouth * 40, w = 50 - mouth * 12 + 7 * Math.sin(t * 9);
      g.roundRect(mx - w / 2, my - h / 2, w, h, Math.min(h / 2, w / 2)); g.fill();
    } else if (mood === "think") { for (let i = 0; i < 3; i++) { const k = 5 + 3 * Math.max(0, Math.sin(t * 6 - i)); g.moveTo(mx - 24 + i * 24 + k, my); g.arc(mx - 24 + i * 24, my, k, 0, 7); } g.fill(); }
    else if (mood === "alert") { g.moveTo(mx - 20, my + 4); g.lineTo(mx + 20, my + 4); g.stroke(); }
    else { g.lineWidth = 11; g.arc(mx, my - 16, 28, Math.PI * 0.14, Math.PI * 0.86); g.stroke(); }
    tex.needsUpdate = true;
  }

  const still = reducedMotion();
  return {
    root,
    /** look: pointer direction in -1..1; travel: how fast the camera is moving, for leaning */
    update(t: number, dt: number, look: { x: number; y: number }, travel: number) {
      const age = (performance.now() - S.gestureAt) / 1000;
      const dur = S.gesture === "wave" ? 2.6 : S.gesture === "cheer" ? 2.2 : 3.2;
      const act = S.gesture && age < dur ? S.gesture : "";
      blink -= dt; if (blink < 0) blink = 2 + Math.random() * 3.5;
      mouth += (S.level - mouth) * 0.55;
      gx += (look.x - gx) * 0.08; gy += (look.y - gy) * 0.08;
      want.set(LED[S.mood]); led.lerp(want, 0.12); glowMat.color.copy(led).multiplyScalar(1.5 + mouth * 1.2);
      think += ((S.mood === "think" ? 1 : 0) - think) * 0.1;
      const k = still ? 0 : 1, talk = S.talking ? 1 : 0;
      const beat = Math.sin(t * 5.1) * 0.5 + Math.sin(t * 3.3 + 1) * 0.5;
      // Right arm waves, points or talks; left arm mirrors more quietly.
      go("az", act === "wave" ? 2.25 : act === "cheer" ? 2.6 : act === "point" ? 1.35 : 0.24 + talk * 0.32, dt);
      go("fz", act === "wave" ? 0.55 + 0.5 * Math.sin(t * 11) * k : act === "cheer" ? 0.2 : act === "point" ? 0.1 : 0.15 + think * 0.2, dt, 16);
      go("ax", (talk && !act ? -0.55 + beat * 0.28 * k : 0) - think * 1.9, dt);
      go("lz", act === "cheer" ? -2.6 : -0.24 - talk * 0.12, dt);
      go("lx", talk && !act ? -0.32 - beat * 0.2 * k : 0, dt);
      go("flx", talk ? -0.75 : -0.16, dt);
      go("tilt", act === "wave" ? 0.12 : S.mood === "think" ? -0.14 : Math.sin(t * 0.7) * 0.03 * k + talk * beat * 0.05, dt, 6);
      J.aR.rotation.set(p.ax, 0, p.az); J.fR.rotation.set(p.flx * (act ? 0.2 : 1), 0, p.fz);
      J.aL.rotation.set(p.lx, 0, p.lz); J.fL.rotation.set(p.flx, 0, -0.12);
      const hop = act === "cheer" ? Math.abs(Math.sin(age * 6)) * 0.14 : 0;
      lift += (hop - lift) * 0.4;
      J.body.position.y = baseY + lift + Math.sin(t * 1.9) * 0.008 * k;
      J.body.rotation.set(THREE.MathUtils.clamp(travel * 0.05, -0.2, 0.2), Math.sin(t * 0.6) * 0.04 * k + (act === "point" ? 0.22 : 0), 0);
      J.head.rotation.set(-gy * 0.28 - 0.02 - mouth * 0.05, gx * 0.55, p.tilt);
      const bend = Math.max(0, Math.min(0.5, Math.abs(travel) * 0.1)) + lift;
      J.lL.rotation.x = -bend; J.lR.rotation.x = -bend * 0.8; J.sL.rotation.x = bend * 1.6; J.sR.rotation.x = bend * 1.4;
      root.position.y += Math.sin(t * 1.3) * 0.045 * k;
      J.disc.rotation.y += dt * 0.25 * k;
      drawFace(t);
    },
  };
}

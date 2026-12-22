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
    else { const q = m.material as THREE.MeshStandardMaterial; q.envMapIntensity = n === "visor" ? 0.7 : 1; if (n === "skin") q.aoMap = q.roughnessMap; } // red channel: occlusion baked in Blender
  });

  let blink = 2, gx = 0, gy = 0, mouth = 0, wide = 0, think = 0, nod = 0, was = 0, pose = 0, poseAt = 0, hy = 0, hp = 0, pt = 0, squash = 0, sv = 0, flew = false;
  const p = { az: 0.28, fz: 0.15, ax: 0, frx: 0, lz: -0.28, lx: 0, flx: 0, flz: -0.12, tilt: 0, lean: 0, twist: 0 };
  const go = (k: keyof typeof p, v: number, dt: number, s = 9) => { p[k] += (v - p[k]) * (1 - Math.exp(-dt * s)); };
  // Hands while talking, changed every second or so like a person making a point: [right swing, spread, elbow, left swing, spread, elbow]
  const TALK = [[-0.5, 0.42, -0.95, -0.42, -0.4, -0.9], [-0.95, 0.3, -1.25, -0.12, -0.3, -0.35], [-0.18, 0.3, -0.4, -0.85, -0.34, -1.2], [-0.6, 0.85, -0.55, -0.6, -0.85, -0.55], [-0.7, -0.05, -1.75, -0.1, -0.26, -0.25]];
  const v = new THREE.Vector3(), down = new THREE.Vector3(0, -1, 0), aimQ = new THREE.Quaternion(), restQ = new THREE.Quaternion(), e = new THREE.Euler();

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
      else { const h = Math.max(5, 58 * open * (talking ? 0.94 : 1)); g.beginPath(); g.roundRect(x - 17, y - h / 2, 34, h, Math.min(17, h / 2)); g.fill(); }
    }
    const mx = 160 + ex * 0.6, my = 146 + ey * 0.3;
    g.beginPath();
    if (talking) {
      const h = 7 + mouth * 42, w = 46 + wide * 16 - mouth * 6;
      g.roundRect(mx - w / 2, my - h / 2, w, h, Math.min(h / 2, w / 2)); g.fill();
    } else if (mood === "think") { for (let i = 0; i < 3; i++) { const k = 5 + 3 * Math.max(0, Math.sin(t * 6 - i)); g.moveTo(mx - 24 + i * 24 + k, my); g.arc(mx - 24 + i * 24, my, k, 0, 7); } g.fill(); }
    else if (mood === "alert") { g.moveTo(mx - 20, my + 4); g.lineTo(mx + 20, my + 4); g.stroke(); }
    else { g.lineWidth = 11; g.arc(mx, my - 16, 28, Math.PI * 0.14, Math.PI * 0.86); g.stroke(); }
    tex.needsUpdate = true;
  }

  const still = reducedMotion();
  return {
    root,
    /** aim: the point in the world he looks at; act.point: where he points; fly: 0 hovering to 1 at full speed;
     *  bank and pitch: how the disc tilts; thrust: how hard it pushes. */
    update(t: number, dt: number, aim: THREE.Vector3, at: THREE.Vector3 | null, fly: number, bank: number, pitch: number) {
      const age = (performance.now() - S.gestureAt) / 1000;
      const dur = S.gesture === "wave" ? 2.6 : S.gesture === "cheer" ? 2.2 : 2.4;
      const act = S.gesture && age < dur && fly < 0.4 ? S.gesture : "";
      const k = still ? 0 : 1, talk = S.talking && fly < 0.4 ? 1 : 0;
      blink -= dt; if (blink < 0) blink = Math.random() < 0.18 ? 0.28 : 1.8 + Math.random() * 3;

      // Head first, eyes make up the rest: that is what reads as eye contact.
      root.updateWorldMatrix(true, false);
      v.copy(aim); root.worldToLocal(v); v.y -= 1.3;
      const yaw = Math.atan2(v.x, v.z), up = Math.atan2(v.y, Math.hypot(v.x, v.z)), c = THREE.MathUtils.clamp;
      hy += (c(yaw, -0.85, 0.85) * 0.82 - hy) * (1 - Math.exp(-dt * 7)); hp += (c(up, -0.5, 0.45) * 0.8 - hp) * (1 - Math.exp(-dt * 7));
      gx += (c((yaw - hy) * 1.7, -1, 1) - gx) * (1 - Math.exp(-dt * 16)); gy += (c((up - hp) * 2, -1, 1) - gy) * (1 - Math.exp(-dt * 16));

      mouth += (S.level - mouth) * (1 - Math.exp(-dt * 26));
      wide += ((/[eis]/.test(S.sound) ? 1 : /[ouwq]/.test(S.sound) ? -1.2 : 0.2) - wide) * (1 - Math.exp(-dt * 18));
      if (mouth - was > 0.09 && nod < 0.02) nod = 0.06; was += (mouth - was) * 0.2; nod *= Math.exp(-dt * 7);
      want.set(LED[S.mood]); led.lerp(want, 0.12); glowMat.color.copy(led).multiplyScalar(1.5 + mouth * 0.9 + fly * 1.4);
      think += ((S.mood === "think" ? 1 : 0) - think) * (1 - Math.exp(-dt * 6));
      if (talk && t > poseAt) { poseAt = t + 0.75 + Math.random() * 0.9; pose = (pose + 1 + Math.floor(Math.random() * (TALK.length - 1))) % TALK.length; }
      const h = talk ? TALK[pose] : null, soft = Math.sin(t * 1.1) * 0.05 * k;

      // Arms: trail behind in flight, gesture in talk, hang loosely otherwise.
      go("ax", fly > 0.2 ? 0.9 * fly : act ? 0 : h ? h[0] - mouth * 0.12 : soft - think * 1.9, dt, 7);
      go("az", act === "wave" ? 2.25 : act === "cheer" ? 2.6 : h ? h[1] : 0.24 + fly * 0.25, dt, 7);
      go("frx", act ? 0 : h ? h[2] : -0.18 - think * 0.5, dt, 7);
      go("fz", act === "wave" ? 0.55 + 0.5 * Math.sin(t * 11) * k : act === "cheer" ? 0.2 : 0.12, dt, 16);
      go("lx", fly > 0.2 ? 0.9 * fly : act === "cheer" ? 0 : h ? h[3] - mouth * 0.1 : -soft, dt, 7);
      go("lz", act === "cheer" ? -2.6 : h ? h[4] : -0.24 - fly * 0.25, dt, 7);
      go("flx", act === "cheer" ? 0 : h ? h[5] : -0.18, dt, 7);
      go("tilt", act === "wave" ? 0.13 : S.mood === "think" ? -0.16 : talk ? Math.sin(t * 0.9) * 0.09 : Math.sin(t * 0.45) * 0.06 * k, dt, 4);
      go("lean", talk ? 0.09 : 0, dt, 3); go("twist", h ? (h[0] - h[3]) * 0.16 : 0, dt, 4);
      J.aL.rotation.set(p.lx, 0, p.lz); J.fL.rotation.set(p.flx, 0, p.flz); J.fR.rotation.set(p.frx, 0, p.fz);
      restQ.setFromEuler(e.set(p.ax, 0, p.az)); J.aR.quaternion.copy(restQ); let left = false;
      // Pointing aims the whole arm at the real object.
      pt += ((act === "point" && at ? 1 : 0) - pt) * (1 - Math.exp(-dt * 8));
      if (at && pt > 0.01) {
        v.copy(at); J.body.worldToLocal(v); left = v.x < -0.1;
        const arm = left ? J.aL : J.aR, fore = left ? J.fL : J.fR;
        aimQ.setFromUnitVectors(down, v.sub(arm.position).normalize()); arm.quaternion.slerp(aimQ, pt); fore.rotation.x *= 1 - pt; fore.rotation.z *= 1 - pt;
      }

      // Landing squashes the knees, then he straightens up.
      if (flew && fly < 0.15) { sv = 2.1; flew = false; } if (fly > 0.6) flew = true;
      sv += (-squash * 150 - sv * 13) * dt; squash += sv * dt * k;
      const hop = act === "cheer" ? Math.abs(Math.sin(age * 6)) * 0.14 : 0, bend = c(fly * 0.42 + squash * 1.6 + hop * 0.6, 0, 0.7);
      J.body.position.y = baseY + hop - bend * 0.12 + Math.sin(t * 1.9) * 0.008 * k;
      J.body.rotation.set(p.lean - pitch * 0.35 + fly * 0.12, hy * 0.28 + p.twist, -bank * 0.45);
      J.head.rotation.set(-hp * 0.9 - p.lean * 0.6 + nod - mouth * 0.03, hy * 0.72, p.tilt - bank * 0.3);
      J.lL.rotation.x = -bend; J.lR.rotation.x = -bend * 0.8; J.sL.rotation.x = bend * 1.6; J.sR.rotation.x = bend * 1.4;
      root.rotation.x = pitch; root.rotation.z = bank;
      J.disc.rotation.y += dt * 0.25 * k;
      drawFace(t);
    },
  };
}

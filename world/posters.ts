// The city's billboards. Every word comes from content/profile.ts.
import * as THREE from "three";

type Draw = (g: CanvasRenderingContext2D, w: number, h: number) => void;
const face = () => getComputedStyle(document.documentElement).getPropertyValue("--f-display").trim() || "sans-serif";

function fit(g: CanvasRenderingContext2D, s: string, x: number, y: number, w: number, weight = 700, max = 999) {
  let px = max;
  g.font = `${weight} 100px ${face()}`;
  px = Math.min(max, (w / g.measureText(s).width) * 100);
  g.font = `${weight} ${px}px ${face()}`;
  g.fillText(s, x, y + px * 0.72);
  return px * 0.86;
}

// A dark LED panel: the light comes from the words and the picture, not from the background.
const panel = (g: CanvasRenderingContext2D, w: number, h: number, dark: string, warm: string, x: number, y: number) => {
  const bg = g.createRadialGradient(w * x, h * y, 0, w * x, h * y, Math.max(w, h) * 0.75);
  bg.addColorStop(0, warm); bg.addColorStop(1, dark); g.fillStyle = bg; g.fillRect(0, 0, w, h); g.textBaseline = "alphabetic";
};
const lit = (g: CanvasRenderingContext2D, ink: string, glow = 0) => { g.fillStyle = ink; g.shadowColor = ink; g.shadowBlur = glow; };
const candles: Draw = (g, w, h) => {
  const v: [number, number, number][] = [[0.84, 0.10, 1], [0.76, 0.14, 1], [0.74, 0.10, 0], [0.58, 0.18, 1], [0.50, 0.13, 0], [0.36, 0.22, 1], [0.16, 0.25, 1]];
  v.forEach(([y, k, up], i) => { const x = w * (0.47 + i * 0.072); lit(g, up ? "#38e0cc" : "#ff3b55", 26); g.fillRect(x, h * y, w * 0.04, h * k); g.fillRect(x + w * 0.0175, h * (y - 0.07), w * 0.005, h * (k + 0.13)); });
  g.shadowBlur = 0;
};

const ADS: Record<string, [number, number, Draw]> = {
  ad0: [768, 1188, (g, w, h) => {
    panel(g, w, h, "#070705", "#2b2403", 0.5, 0.42);
    lit(g, "#ffe11a", 30); let y = h * 0.055; y += fit(g, "Top", w * 0.08, y, w * 0.84, 700, 250) + h * 0.005; y += fit(g, "50", w * 0.065, y, w * 0.87, 700, 640) + h * 0.02;
    lit(g, "#fff8d2", 8); y += fit(g, "of 15,000+", w * 0.08, y, w * 0.84, 600, 150) + h * 0.005; fit(g, "CodeSprint 2026", w * 0.08, y, w * 0.84, 600);
    g.shadowBlur = 0;
  }],
  ad1: [1280, 726, (g, w, h) => {
    panel(g, w, h, "#030a14", "#0b3a6b", 0.78, 0.55); candles(g, w, h);
    lit(g, "#ffffff", 14); let y = h * 0.1; y += fit(g, "WorldQuant", w * 0.05, y, w * 0.66) + h * 0.05;
    lit(g, "#8fd0ff", 8); y += fit(g, "Research Consultant", w * 0.05, y, w * 0.5) + h * 0.03; fit(g, "Expert level", w * 0.05, y, w * 0.4, 600, 100);
    g.shadowBlur = 0;
  }],
  // The vest is the one on the Work floor, rendered by art/poster_vest.py.
  ad2: [768, 1344, (g, w, h) => {
    panel(g, w, h, "#050807", "#1f3b33", 0.5, 0.5);
    lit(g, "#f3d9a4", 18); fit(g, "East Vest", w * 0.08, h * 0.045, w * 0.84);
    lit(g, "#ffffff", 6); fit(g, "Devshri Dhar", w * 0.08, h * 0.845, w * 0.5, 600); fit(g, "CMO", w * 0.08, h * 0.895, w * 0.5, 600, 92);
    g.shadowBlur = 0;
  }],
  // The real medal, cut out of its photo by art/medal_cut.py. The picture is added when it has loaded.
  ad4: [1536, 768, (g, w, h) => {
    const bg = g.createRadialGradient(w * 0.24, h * 0.5, h * 0.1, w * 0.24, h * 0.5, w * 0.8);
    bg.addColorStop(0, "#3a2c12"); bg.addColorStop(1, "#0d0b08");
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    g.fillStyle = "#ffd564"; let t = h * 0.13;
    t += fit(g, "School gold medalist", w * 0.5, t, w * 0.45, 700) + h * 0.06;
    for (const l of ["Sportsman", "Presenter"]) t += fit(g, l, w * 0.5, t, w * 0.45, 700, 176) + h * 0.05;
  }],
};
const BLADES: [string, string][] = [["Python", "#ff4a62"], ["Museum", "#58c0ff"], ["UI/UX", "#ffe11a"], ["East Vest", "#f3d9a4"], ["Web design", "#58c0ff"], ["संग्रहालय", "#ffe11a"], ["Chess", "#58c0ff"], ["Code", "#ff4a62"], ["नमस्ते", "#58c0ff"]];

export function posterTexture(name: string): THREE.CanvasTexture | null {
  const c = document.createElement("canvas"), g = c.getContext("2d")!;
  if (ADS[name]) {
    const [w, h, draw] = ADS[name]; c.width = w; c.height = h; draw(g, w, h);
    if (name === "ad4") return hangMedal(tex(c), g, w, h);
    if (name === "ad2") { const t = tex(c), im = new Image(); im.onload = () => { const vh = h * 0.64, vw = (vh * im.width) / im.height; g.drawImage(im, (w - vw) / 2, h * 0.185, vw, vh); t.needsUpdate = true; }; im.src = "/exhibits/vest-cut.webp"; return t; }
  } else if (name.startsWith("blade")) {
    const [t, ink] = BLADES[+name.slice(5)] ?? BLADES[0];
    c.width = 144; c.height = 512; g.fillStyle = "#07090b"; g.fillRect(0, 0, 144, 512);
    g.strokeStyle = ink; g.lineWidth = 5; g.shadowColor = ink; g.shadowBlur = 16; g.strokeRect(13, 13, 118, 486);
    g.save(); g.translate(72, 256); g.rotate(-Math.PI / 2); g.fillStyle = ink; g.textAlign = "center"; g.textBaseline = "middle";
    g.font = `700 100px ${face()}`; const px = Math.min(104, (410 / g.measureText(t).width) * 100); g.font = `700 ${px}px ${face()}`; g.fillText(t, 0, 6); g.restore();
  } else return null;
  return tex(c);
}

function hangMedal(t: THREE.CanvasTexture, g: CanvasRenderingContext2D, w: number, h: number) {
  const im = new Image();
  im.onload = () => {
    const mh = h * 0.86, mw = (mh * im.width) / im.height, x = w * 0.24, y = h * 0.115, eye = y + mh * 0.055;
    const strap = (s: number, c: string) => { g.fillStyle = c; g.beginPath(); g.moveTo(x + s * w * 0.1, -4); g.lineTo(x + s * w * 0.045, -4); g.lineTo(x - s * 8, eye); g.lineTo(x + s * 16, eye); g.fill(); };
    strap(-1, "#8f1226");
    g.shadowColor = "rgba(0,0,0,.6)"; g.shadowBlur = 40; g.shadowOffsetY = 16; g.drawImage(im, x - mw / 2, y, mw, mh); g.shadowColor = "transparent";
    strap(1, "#d3203f");
    t.needsUpdate = true;
  };
  im.src = "/exhibits/medal-cut.webp";
  return t;
}

/** The screen on the Skills desk: this site's own chat code, typed in. */
export function codeScreen(lines: string[]) {
  const c = document.createElement("canvas"); c.width = 1024; c.height = 548;
  const t = tex(c), g = c.getContext("2d")!;
  const colors = ["#8fd8ff", "#ffe11a", "#eef3f5", "#ff6d84"];
  let last = -1;
  return { t, draw(time: number) {
    const n = Math.floor(time * 16) % (lines.join("").length + 90);
    if (n === last) return; last = n;
    g.fillStyle = "#0a141b"; g.fillRect(0, 0, 1024, 548);
    g.font = "26px ui-monospace, Menlo, monospace";
    let left = n;
    lines.forEach((l, i) => { if (left <= 0) return; g.fillStyle = colors[i % 4]; g.fillText(l.slice(0, left), 44, 62 + i * 38); left -= l.length; });
    t.needsUpdate = true;
  } };
}

export function signTexture(text: string, color: string) {
  const c = document.createElement("canvas"); c.width = 704; c.height = 80; const g = c.getContext("2d")!;
  g.fillStyle = color; g.font = `700 78px ${face()}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(text, 352, 44);
  const t = tex(c); t.flipY = true; return t;
}

export function plainScreen(bg: string, ink: string, text: string) {
  const c = document.createElement("canvas"); c.width = 640; c.height = 368; const g = c.getContext("2d")!;
  g.fillStyle = bg; g.fillRect(0, 0, 640, 368); g.fillStyle = ink; let y = 60;
  for (const l of text.split("\n")) y += fit(g, l, 50, y, 540, 700, 120) + 6;
  return tex(c);
}

function tex(c: HTMLCanvasElement) {
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t;
}

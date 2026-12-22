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

const poster = (bg: string, ink: string, lines: [string, number?][], accent?: Draw): Draw => (g, w, h) => {
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  accent?.(g, w, h);
  g.fillStyle = ink; g.textBaseline = "alphabetic";
  let y = h * 0.07;
  for (const [s, max] of lines) y += fit(g, s, w * 0.07, y, w * 0.86, 700, max) + h * 0.012;
};

const stripes = (c: string): Draw => (g, w, h) => {
  g.fillStyle = c;
  for (let i = -2; i < 14; i++) { g.beginPath(); const x = (i * w) / 7; g.moveTo(x, h); g.lineTo(x + w * 0.07, h); g.lineTo(x + w * 0.07 + h * 0.08, h * 0.92); g.lineTo(x + h * 0.08, h * 0.92); g.fill(); }
};
const candles: Draw = (g, w, h) => {
  const v = [0.1, 0.16, 0.13, 0.22, 0.2, 0.3, 0.38];
  v.forEach((k, i) => { g.fillStyle = i % 3 === 2 ? "#ff2b4a" : "#ffffff"; const x = w * (0.09 + i * 0.123), y = h * (0.9 - k); g.fillRect(x, y, w * 0.07, h * (0.05 + k * 0.28)); g.fillRect(x + w * 0.031, y - h * 0.03, w * 0.008, h * (0.11 + k * 0.28)); });
};

const ADS: Record<string, [number, number, Draw]> = {
  ad0: [512, 792, poster("#ffe11a", "#0a0f13", [["TOP"], ["50", 275], ["of 15,000+"], ["CodeSprint 2026"]], stripes("#0a0f13"))],
  ad1: [1024, 580, poster("#0d6fd0", "#ffffff", [["Research Consultant", 130], ["WorldQuant"], ["Expert level", 110]], candles)],
  ad2: [512, 896, poster("#e0203a", "#fff4f4", [["EAST"], ["VEST"], ["Devshri Dhar"], ["CMO", 170]], stripes("#7d0a1d"))],
  ad4: [1024, 512, (g, w, h) => {
    g.fillStyle = "#17120a"; g.fillRect(0, 0, w, h);
    const x = w * 0.17, y = h * 0.6, r = h * 0.25; // a medal on its ribbon
    g.fillStyle = "#ff2b4a"; g.beginPath(); g.moveTo(x - r, 0); g.lineTo(x - r * 0.3, 0); g.lineTo(x + r * 0.35, y - r * 0.7); g.lineTo(x - r * 0.35, y - r * 0.7); g.fill();
    g.fillStyle = "#c81c38"; g.beginPath(); g.moveTo(x + r, 0); g.lineTo(x + r * 0.3, 0); g.lineTo(x - r * 0.35, y - r * 0.7); g.lineTo(x + r * 0.35, y - r * 0.7); g.fill();
    g.fillStyle = "#e0a02c"; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    g.fillStyle = "#ffd564"; g.beginPath(); g.arc(x, y, r * 0.8, 0, 7); g.fill();
    g.fillStyle = "#17120a"; g.font = `700 ${r * 1.15}px ${face()}`; g.textAlign = "center"; g.fillText("1", x, y + r * 0.4); g.textAlign = "left";
    g.fillStyle = "#ffd564"; let t = h * 0.12;
    for (const l of ["School gold medalist", "Sportsman", "Presenter"]) t += fit(g, l, w * 0.35, t, w * 0.59, 700, 150) + h * 0.06;
  }],
};
const BLADES: [string, string, string][] = [["Python", "#ff2b4a", "#fff"], ["Museum", "#2ea8ff", "#04121c"], ["UI/UX", "#ffe11a", "#0a0f13"], ["East Vest", "#ff2b4a", "#fff"], ["Web design", "#2ea8ff", "#04121c"], ["संग्रहालय", "#ffe11a", "#0a0f13"], ["Chess", "#2ea8ff", "#04121c"], ["Code", "#ff2b4a", "#fff"], ["नमस्ते", "#2ea8ff", "#04121c"]];

export function posterTexture(name: string): THREE.CanvasTexture | null {
  const c = document.createElement("canvas"), g = c.getContext("2d")!;
  if (ADS[name]) {
    const [w, h, draw] = ADS[name]; c.width = w; c.height = h; draw(g, w, h);
  } else if (name.startsWith("blade")) {
    const [t, bg, ink] = BLADES[+name.slice(5)] ?? BLADES[0];
    c.width = 144; c.height = 512; g.fillStyle = bg; g.fillRect(0, 0, 144, 512);
    g.save(); g.translate(72, 256); g.rotate(-Math.PI / 2); g.fillStyle = ink; g.textAlign = "center"; g.textBaseline = "middle";
    g.font = `700 100px ${face()}`; const px = Math.min(118, (440 / g.measureText(t).width) * 100); g.font = `700 ${px}px ${face()}`; g.fillText(t, 0, 6); g.restore();
  } else return null;
  return tex(c);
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

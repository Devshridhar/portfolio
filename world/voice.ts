// Zari's voice: plays a recorded line or a live answer and reports its loudness, which moves the mouth.
import recorded from "@/content/voice.json";
import { S } from "./state";

const files = recorded as Record<string, string>;
let ctx: AudioContext | null = null, analyser: AnalyserNode, src: AudioBufferSourceNode | null = null;
let on = false, run = 0;

export const soundOn = () => on;
export const setSound = async (v: boolean) => {
  on = v;
  if (v && !ctx) {
    ctx = new AudioContext();
    analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    analyser.connect(ctx.destination);
  }
  if (v) await ctx!.resume();
  else hush();
  window.dispatchEvent(new Event("sound"));
};

export const hush = () => {
  run++;
  try { src?.stop(); } catch {}
  src = null; S.talking = false; S.level = 0;
  if (typeof speechSynthesis !== "undefined") speechSynthesis.cancel();
};

// Stand-in voice for text without a recording: whatever clear English voice this device has.
function device(text: string): Promise<void> | null {
  if (typeof speechSynthesis === "undefined") return null;
  const vs = speechSynthesis.getVoices().filter((v) => v.lang.startsWith("en"));
  const best = vs.find((v) => /samantha|google uk english female|aria|jenny|zira|karen|moira/i.test(v.name)) ?? vs[0];
  if (!best) return null;
  const u = new SpeechSynthesisUtterance(text);
  u.voice = best; u.pitch = 1.25; u.rate = 1.05;
  return new Promise((done) => { u.onend = u.onerror = () => done(); speechSynthesis.speak(u); });
}

const caption = (text: string) => window.dispatchEvent(new CustomEvent("zari:caption", { detail: text }));

/** Say a line. Captions always show; sound plays only once the visitor has turned it on. */
export async function say(text: string, wav?: ArrayBuffer): Promise<void> {
  hush();
  const me = run;
  caption(text);
  let buf: AudioBuffer | null = null;
  if (on && ctx) {
    try {
      const data = wav ?? (files[text] ? await (await fetch(files[text])).arrayBuffer() : null);
      if (data) buf = await ctx.decodeAudioData(data.slice(0));
    } catch {}
  }
  if (me !== run) return;
  S.talking = true;
  if (!buf || !ctx) {
    // No recording or no sound: mouth the words for about as long as they take to read.
    const t0 = performance.now();
    let len = Math.min(9000, 700 + text.length * 52);
    const spoken = on ? device(text) : null;
    if (spoken) { len = 30000; spoken.then(() => { len = 0; }); }
    await new Promise<void>((done) => {
      const tick = () => {
        if (me !== run) return done();
        const t = performance.now() - t0;
        S.level = 0.35 + 0.35 * Math.sin(t / 55) * Math.sin(t / 131);
        if (t > len) { S.talking = false; S.level = 0; return done(); }
        requestAnimationFrame(tick);
      };
      tick();
    });
    return;
  }
  const node = ctx.createBufferSource();
  src = node; node.buffer = buf; node.connect(analyser); node.start();
  const wave = new Float32Array(analyser.fftSize);
  await new Promise<void>((done) => {
    node.onended = () => { if (me === run) { S.talking = false; S.level = 0; } done(); };
    const tick = () => {
      if (me !== run || !S.talking) return;
      analyser.getFloatTimeDomainData(wave);
      let sum = 0;
      for (const v of wave) sum += v * v;
      S.level += (Math.min(1, Math.sqrt(sum / wave.length) * 5) - S.level) * 0.5;
      requestAnimationFrame(tick);
    };
    tick();
  });
}

/** Short interface sounds, made in code so there is nothing to download. */
export function blip(kind: "tick" | "core" | "lift") {
  if (!on || !ctx) return;
  const notes = kind === "core" ? [660, 990, 1320] : kind === "lift" ? [220, 330] : [880];
  notes.forEach((f, i) => {
    const o = ctx!.createOscillator(), g = ctx!.createGain(), t = ctx!.currentTime + i * 0.07;
    o.type = kind === "lift" ? "sine" : "triangle"; o.frequency.value = f;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(kind === "tick" ? 0.025 : 0.06, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.28);
    o.connect(g).connect(ctx!.destination); o.start(t); o.stop(t + 0.3);
  });
}

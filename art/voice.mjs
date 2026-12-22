// Records Zari's fixed lines with Gemini text-to-speech. Only lines without a recording are sent.
// Usage: node --env-file=.env.local art/voice.mjs
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { lines } from "../content/lines.ts";
import { work, education, skills, records } from "../content/profile.ts";

const MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"];
const VOICE = "Leda", OUT = "public/voice";
const id = (t) => createHash("sha1").update(t).digest("hex").slice(0, 10);
const all = [...new Set([...Object.values(lines), ...[...work, ...education, ...skills, ...records.flatMap((w) => w.items)].map((x) => x.guide)])];
mkdirSync(OUT, { recursive: true });
const keep = new Set(all.map((t) => id(t) + ".mp3"));
for (const f of readdirSync(OUT)) if (f.endsWith(".mp3") && !keep.has(f)) rmSync(`${OUT}/${f}`);

let m = 0, stopped = "";
for (const text of all) {
  const file = `${OUT}/${id(text)}.mp3`;
  if (existsSync(file)) continue;
  while (m < MODELS.length) {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODELS[m]}:generateContent`, {
      method: "POST",
      headers: { "content-type": "application/json", "x-goog-api-key": process.env.GEMINI_API_KEY },
      body: JSON.stringify({ contents: [{ parts: [{ text }] }], generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: VOICE } } } } }),
    });
    const d = await r.json();
    const p = d.candidates?.[0]?.content?.parts?.[0]?.inlineData;
    if (p) {
      const raw = p.mimeType.includes("wav") ? [] : ["-f", "s16le", "-ar", "24000", "-ac", "1"];
      execFileSync("ffmpeg", ["-y", "-loglevel", "error", ...raw, "-i", "-", "-af", "silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-16:TP=-1.5", "-ar", "24000", "-ac", "1", "-b:a", "48k", file], { input: Buffer.from(p.data, "base64") });
      console.log("recorded", MODELS[m], text.slice(0, 50));
      break;
    }
    const msg = d.error?.message ?? JSON.stringify(d).slice(0, 200);
    if (r.status === 429 && /PerMinute|per minute/i.test(JSON.stringify(d))) { console.log("minute limit, waiting"); await new Promise((s) => setTimeout(s, 25000)); continue; }
    console.log(MODELS[m], r.status, msg.slice(0, 220)); m++;
  }
  if (m === MODELS.length) { stopped = "no model has quota left"; break; }
}
const have = readdirSync(OUT).filter((f) => f.endsWith(".mp3"));
writeFileSync("content/voice.json", JSON.stringify(Object.fromEntries(all.filter((t) => have.includes(id(t) + ".mp3")).map((t) => [t, `/voice/${id(t)}.mp3`])), null, 1) + "\n");
console.log(`${have.length} of ${all.length} lines recorded.`, stopped);

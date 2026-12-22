import { profile, work, education, skills, records } from "@/content/profile";

const MODEL = process.env.GEMINI_MODEL || "gemini-flash-lite-latest";

// Text-to-speech, best first. The free tier has small limits; when they run out the answer stays as text.
const TTS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"];

const FACTS = JSON.stringify({
  profile,
  work: work.map(({ guide, ...w }) => w),
  education: education.map(({ guide, ...e }) => e),
  skills: skills.map(({ guide, ...s }) => s),
  records: records.map((w) => ({ wing: w.title, items: w.items.map(({ guide, image, ...i }) => i) })),
});

const SYSTEM = `You are Zari, a small, friendly, witty robot who guides visitors through a digital museum about Devshri Dhar. Your words are spoken aloud.
Answer visitors' questions about Devshri in 1 to 3 short sentences of plain text: no asterisks, stage directions, emoji or markdown.
Use ONLY these facts. If something isn't in the facts, say you don't know and suggest emailing ${profile.email}.
Answer the question and stop: no closing line, no invitation to explore the museum.
Never invent projects, numbers, dates, employers or opinions. Refer to Devshri by name, never with he/she.
If asked about something unrelated to Devshri, steer back to the museum politely.
When asked about education or schooling, mention St. Joseph's School (ISC, PCMB) first, then NIOS, alongside Rishihood University.
When asked about achievements or CodeSprint, include the CodeSprint 2026 Top 50 rank out of 15,000+ participants.
FACTS: ${FACTS}`;

// shortcut: in-memory limits reset when the serverless instance restarts; move to Vercel KV if abuse shows up.
const hits = new Map<string, number[]>();
let day = new Date().toDateString(), dayCount = 0;
const PER_IP = 15, WINDOW = 10 * 60_000, DAILY = 400;

export async function POST(req: Request) {
  const key = process.env.GEMINI_API_KEY;
  if (!key) return Response.json({ error: "The guide's chat is offline right now. Email Devshri instead." }, { status: 503 });

  const ip = req.headers.get("x-forwarded-for")?.split(",")[0] ?? "local";
  const now = Date.now();
  const recent = (hits.get(ip) ?? []).filter((t) => now - t < WINDOW);
  if (new Date().toDateString() !== day) { day = new Date().toDateString(); dayCount = 0; }
  if (recent.length >= PER_IP || dayCount >= DAILY)
    return Response.json({ error: "That's a lot of questions. Give me a few minutes, or email Devshri." }, { status: 429 });
  hits.set(ip, [...recent, now]);
  dayCount++;

  let messages: { role: string; text: string }[], voice = false;
  try {
    ({ messages, voice } = await req.json());
    if (!Array.isArray(messages) || messages.length === 0 || messages.length > 10) throw 0;
    messages = messages.map((m) => ({ role: m.role === "guide" ? "model" : "user", text: String(m.text).slice(0, 400) }));
  } catch {
    return Response.json({ error: "I didn't understand that request." }, { status: 400 });
  }

  const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`, {
    method: "POST",
    signal: AbortSignal.timeout(20_000),
    headers: { "content-type": "application/json", "x-goog-api-key": key },
    body: JSON.stringify({
      systemInstruction: { parts: [{ text: SYSTEM }] },
      contents: messages.map((m) => ({ role: m.role, parts: [{ text: m.text }] })),
      generationConfig: { maxOutputTokens: 200, temperature: 0.6 },
    }),
  }).catch(() => null);
  if (!r?.ok) return Response.json({ error: "I lost my train of thought. Ask again in a moment." }, { status: 502 });
  const d = await r.json();
  const reply = d.candidates?.[0]?.content?.parts?.map((p: { text?: string }) => p.text ?? "").join("").trim();
  const text = reply || "I don't have an answer for that one. Try email.";

  // The text goes out at once, the speech follows on the same response. Only our own answers are ever spoken.
  const enc = new TextEncoder();
  return new Response(new ReadableStream({
    async start(out) {
      out.enqueue(enc.encode(JSON.stringify({ reply: text }) + "\n"));
      const audio = voice === true ? await speak(text.slice(0, 500), key) : null;
      if (audio) out.enqueue(enc.encode(JSON.stringify({ audio }) + "\n"));
      out.close();
    },
  }), { headers: { "content-type": "application/x-ndjson; charset=utf-8", "cache-control": "no-store" } });
}

async function speak(text: string, key: string): Promise<string | null> {
  for (const model of TTS) {
    try {
      const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
        method: "POST",
        signal: AbortSignal.timeout(12_000),
        headers: { "content-type": "application/json", "x-goog-api-key": key },
        body: JSON.stringify({
          contents: [{ parts: [{ text }] }],
          generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: "Leda" } } } },
        }),
      });
      const d = r.ok ? await r.json() : null;
      const part = d?.candidates?.[0]?.content?.parts?.[0]?.inlineData;
      if (part?.mimeType?.includes("wav")) return part.data;
    } catch {}
  }
  return null;
}

"use client";
import { useEffect, useRef, useState } from "react";
import { S } from "@/world/state";
import { hush, say, soundOn } from "@/world/voice";

type Msg = { role: "user" | "guide"; text: string };
const SUGGESTIONS = ["What is Devshri working on now?", "What has Devshri won?", "Is Devshri open to work?"];
const LIMIT = 400;

// A conversation with Zari. The answer arrives as text first, then as speech if sound is on.
export default function Chat({ home, onClose }: { home: boolean; onClose: () => void }) {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const alive = useRef(true);

  const close = () => { onClose(); document.querySelector<HTMLButtonElement>(".zari-hit")?.focus(); };
  const closeRef = useRef(close);
  useEffect(() => { closeRef.current = close; });
  useEffect(() => {
    alive.current = true;
    input.current?.focus({ preventScroll: true });
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && closeRef.current();
    window.addEventListener("keydown", onKey);
    return () => { alive.current = false; window.removeEventListener("keydown", onKey); S.mood = "calm"; hush(); };
  }, []);
  useEffect(() => { log.current?.scrollTo({ top: log.current.scrollHeight }); }, [msgs, busy]);

  const ask = async (text: string) => {
    text = text.trim();
    if (!text || busy) return;
    setDraft("");
    const next: Msg[] = [...msgs, { role: "user", text }];
    setMsgs(next); setBusy(true);
    hush(); S.mood = "think";
    const voice = soundOn();
    let reply = "", spoken = false;
    const tell = (wav?: ArrayBuffer) => { if (!alive.current || spoken) return; spoken = true; S.mood = "calm"; say(reply, wav); };
    try {
      const r = await fetch("/api/guide", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ messages: next.slice(-10), voice }) });
      if (!r.ok || !r.body) {
        const d = await r.json().catch(() => ({}));
        reply = d.error ?? "I couldn't answer that. Try again in a moment.";
        S.mood = "alert"; setMsgs((m) => [...m, { role: "guide", text: reply }]);
        setTimeout(() => { S.mood = "calm"; }, 2500);
        return;
      }
      // One JSON object per line: {"reply"} and then, if there is a recording, {"audio"}.
      const rd = r.body.pipeThrough(new TextDecoderStream()).getReader();
      let buf = "";
      for (;;) {
        const { done, value } = await rd.read();
        buf += value ?? "";
        const parts = buf.split("\n"); buf = parts.pop() ?? "";
        for (const p of parts.filter(Boolean)) {
          const d = JSON.parse(p);
          if (d.reply) { reply = d.reply; setMsgs((m) => [...m, { role: "guide", text: d.reply }]); setBusy(false); if (!voice) tell(); }
          if (d.audio) tell(Uint8Array.from(atob(d.audio), (c) => c.charCodeAt(0)).buffer);
        }
        if (done) break;
      }
      if (reply) tell();
    } catch {
      S.mood = "alert"; setTimeout(() => { S.mood = "calm"; }, 2500);
      if (!reply) setMsgs((m) => [...m, { role: "guide", text: "I lost the connection. Check your network and ask again." }]);
    } finally { setBusy(false); }
  };

  return (
    <section className="chat" data-home={home} role="dialog" aria-label="Chat with Zari" data-lenis-prevent>
      <div className="chat-head">
        <h2>Ask Zari about Devshri</h2>
        <button onClick={close} aria-label="Close chat">Close</button>
      </div>
      <div className="chat-log" ref={log} aria-live="polite">
        {msgs.length === 0 && <div className="chips">{SUGGESTIONS.map((q) => <button key={q} onClick={() => ask(q)}>{q}</button>)}</div>}
        {msgs.map((m, i) => <p key={i} className={`msg ${m.role}`}>{m.text}</p>)}
        {busy && <p className="msg guide">Thinking</p>}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); ask(draft); }}>
        <input ref={input} value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={LIMIT} placeholder="Type a question" aria-label="Your question" />
        <button type="submit" className="btn solid small" disabled={busy || !draft.trim()}>Ask</button>
      </form>
    </section>
  );
}

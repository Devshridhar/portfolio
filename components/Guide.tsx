"use client";
import { useEffect, useRef, useState } from "react";

type Msg = { role: "user" | "guide"; text: string };

const INVITE = "Psst. Click me to talk. Ask me anything about Devshri.";
const MAX_INVITES = 2;
const SUGGESTIONS = ["What is Devshri working on now?", "What has Devshri won?", "Is Devshri open to work?"];
const LIMIT = 400;

// The speech bubble beside the blob, plus the chat panel it opens.
export default function Guide() {
  const [line, setLine] = useState({ text: "", n: 0 });
  const [shown, setShown] = useState("");
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState("dock");
  const [draft, setDraft] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const invites = useRef(0);
  const chatted = useRef(false);

  const speak = (text: string) => setLine((l) => ({ text, n: l.n + 1 }));

  useEffect(() => {
    const onSay = (e: Event) => speak((e as CustomEvent<string>).detail);
    const onOpen = () => setOpen((o) => !o);
    const onMode = (e: Event) => setMode((e as CustomEvent<string>).detail);
    // Any element with data-guide narrates itself on hover or keyboard focus.
    const onOver = (e: Event) => {
      const t = (e.target as HTMLElement).closest?.("[data-guide]") as HTMLElement | null;
      if (t?.dataset.guide) speak(t.dataset.guide);
    };
    window.addEventListener("guide:say", onSay);
    window.addEventListener("guide:open", onOpen);
    window.addEventListener("blob:mode", onMode);
    document.addEventListener("pointerover", onOver);
    document.addEventListener("focusin", onOver);
    return () => {
      window.removeEventListener("guide:say", onSay);
      window.removeEventListener("guide:open", onOpen);
      window.removeEventListener("blob:mode", onMode);
      document.removeEventListener("pointerover", onOver);
      document.removeEventListener("focusin", onOver);
    };
  }, []);

  // Type the line out (the blob ripples while it "speaks"), let it rest, then fold it away.
  // After a quiet spell, remind visitors they can talk, but only a couple of times.
  useEffect(() => {
    if (!line.text) return;
    let i = 0;
    const timers: ReturnType<typeof setTimeout>[] = [];
    const id = setInterval(() => {
      i += 2;
      setShown(line.text.slice(0, i));
      window.dispatchEvent(new Event("guide:talking"));
      if (i >= line.text.length) {
        clearInterval(id);
        timers.push(setTimeout(() => setShown(""), 6000));
        if (!chatted.current && invites.current < MAX_INVITES)
          timers.push(setTimeout(() => { invites.current++; speak(INVITE); }, 14000));
      }
    }, 22);
    return () => { clearInterval(id); timers.forEach(clearTimeout); };
  }, [line]);

  // Esc closes the chat and hands focus back to the blob.
  useEffect(() => {
    if (!open) return;
    chatted.current = true;
    input.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      document.querySelector<HTMLButtonElement>(".blob")?.focus();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [msgs, busy]);

  const ask = async (text: string) => {
    text = text.trim();
    if (!text || busy) return;
    setDraft("");
    const next: Msg[] = [...msgs, { role: "user", text }];
    setMsgs(next);
    setBusy(true);
    try {
      const r = await fetch("/api/guide", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ messages: next.slice(-10) }),
      });
      const d = await r.json();
      const reply = d.reply ?? d.error ?? "I couldn't answer that. Try again in a moment.";
      setMsgs((m) => [...m, { role: "guide", text: reply }]);
      window.dispatchEvent(new Event("guide:talking"));
    } catch {
      setMsgs((m) => [...m, { role: "guide", text: "I lost the connection. Check your network and ask again." }]);
    } finally {
      setBusy(false);
    }
  };

  const close = () => {
    setOpen(false);
    document.querySelector<HTMLButtonElement>(".blob")?.focus();
  };

  return (
    <>
      {/* The typed text is decoration; screen readers get each full line once. */}
      <p className="bubble" data-mode={mode} data-on={!!shown && !open} aria-hidden="true" onClick={() => setOpen(true)}>
        {shown}
      </p>
      <p className="sr" aria-live="polite">{open ? "" : line.text}</p>
      {open && (
        <section className="chat" role="dialog" aria-modal="false" aria-label="Chat with the guide" data-lenis-prevent>
          <div className="chat-head">
            <p>Ask me about Devshri</p>
            <button onClick={close} aria-label="Close chat">Close</button>
          </div>
          <div className="chat-log" ref={log} aria-live="polite">
            {msgs.length === 0 && (
              <div className="chips">
                {SUGGESTIONS.map((q) => (
                  <button key={q} onClick={() => ask(q)}>{q}</button>
                ))}
              </div>
            )}
            {msgs.map((m, i) => (
              <p key={i} className={`msg ${m.role}`}>{m.text}</p>
            ))}
            {busy && <p className="msg guide typing">Thinking</p>}
          </div>
          <form onSubmit={(e) => { e.preventDefault(); ask(draft); }}>
            <input
              ref={input}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              maxLength={LIMIT}
              placeholder="Type a question"
              aria-label="Your question"
            />
            {draft.length > 300 && <span className="count">{LIMIT - draft.length}</span>}
            <button type="submit" disabled={busy || !draft.trim()}>Ask</button>
          </form>
        </section>
      )}
    </>
  );
}

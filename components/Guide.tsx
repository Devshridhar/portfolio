"use client";
import { useEffect, useRef, useState } from "react";

type Msg = { role: "user" | "guide"; text: string };

const INVITE = "Psst. Click me to talk. Ask me anything about Devshri.";

// The speech bubble beside the docked blob, plus the chat panel it opens.
export default function Guide() {
  const [line, setLine] = useState("");
  const [shown, setShown] = useState("");
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState("dock");
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onSay = (e: Event) => setLine((e as CustomEvent<string>).detail);
    const onOpen = () => setOpen((o) => !o);
    const onMode = (e: Event) => setMode((e as CustomEvent<string>).detail);
    // Any element with data-guide narrates itself on hover or focus.
    const onOver = (e: Event) => {
      const t = (e.target as HTMLElement).closest?.("[data-guide]") as HTMLElement | null;
      if (t?.dataset.guide) setLine(t.dataset.guide);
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

  // Type the line out, and make the blob ripple while it "speaks".
  useEffect(() => {
    if (!line) return;
    let i = 0;
    const id = setInterval(() => {
      i += 2;
      setShown(line.slice(0, i));
      window.dispatchEvent(new Event("guide:talking"));
      if (i >= line.length) clearInterval(id);
    }, 22);
    // After a while, remind visitors they can talk to the guide.
    const back = setTimeout(() => { if (line !== INVITE) setLine(INVITE); }, 9000);
    return () => { clearInterval(id); clearTimeout(back); };
  }, [line]);

  useEffect(() => {
    if (open) input.current?.focus();
  }, [open]);
  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [msgs, busy]);

  const ask = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = input.current?.value.trim();
    if (!text || busy) return;
    input.current!.value = "";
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
      setLine(reply.length > 120 ? reply.slice(0, 117) + "…" : reply);
    } catch {
      setMsgs((m) => [...m, { role: "guide", text: "I lost the connection. Check your network and ask again." }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <p
        className="bubble"
        data-mode={mode}
        data-on={!!shown && !open}
        aria-live="polite"
        onClick={() => setOpen(true)}
      >
        {shown}
      </p>
      {open && (
        <section className="chat" aria-label="Chat with the guide" data-lenis-prevent>
          <div className="chat-head">
            <p>Ask me about Devshri</p>
            <button onClick={() => setOpen(false)} aria-label="Close chat">
              Close
            </button>
          </div>
          <div className="chat-log" ref={log}>
            {msgs.length === 0 && (
              <p className="chat-hint">Try: what is Devshri working on now? What has Devshri won?</p>
            )}
            {msgs.map((m, i) => (
              <p key={i} className={`msg ${m.role}`}>
                {m.text}
              </p>
            ))}
            {busy && <p className="msg guide typing">Thinking</p>}
          </div>
          <form onSubmit={ask}>
            <input ref={input} maxLength={400} placeholder="Type a question" aria-label="Your question" />
            <button type="submit" disabled={busy}>
              Ask
            </button>
          </form>
        </section>
      )}
    </>
  );
}

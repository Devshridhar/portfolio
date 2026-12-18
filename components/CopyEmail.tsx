"use client";
import { useState } from "react";

export default function CopyEmail({ email }: { email: string }) {
  const [state, setState] = useState<"idle" | "done" | "failed">("idle");
  return (
    <div className="copy-row">
      <button
        className="btn ghost"
        onClick={async () => {
          try { await navigator.clipboard.writeText(email); setState("done"); setTimeout(() => setState("idle"), 2000); }
          catch { setState("failed"); }
        }}
      >
        {state === "done" ? "Email copied" : "Copy email"}
      </button>
      <span className="copy-note" aria-live="polite">
        {state === "failed" ? "Couldn't copy. Select the address above instead." : ""}
      </span>
    </div>
  );
}

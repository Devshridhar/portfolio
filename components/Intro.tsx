"use client";
import { useEffect, useRef } from "react";
import gsap from "gsap";
import { profile, records, rooms } from "@/content/profile";
import { intro, reducedMotion } from "./bus";

const total = records.reduce((n, w) => n + w.items.length, 0);
// What the archive reports while it powers up: all real counts from the content file.
const LINES = [
  `Opening the archive of ${profile.name}`,
  `${rooms.length + 1} rooms found`,
  `${total} records restored`,
  "Guide online",
];

// The museum boots: status lines type out, then the hall's lights come on and the guide arrives.
export default function Intro() {
  const root = useRef<HTMLDivElement>(null);
  const tlRef = useRef<gsap.core.Timeline | null>(null);

  useEffect(() => {
    const el = root.current!;
    const boot = () => window.dispatchEvent(new Event("hall:boot"));
    const done = () => { intro.done = true; window.dispatchEvent(new Event("intro:done")); };
    let seen = false;
    try { seen = sessionStorage.getItem("intro") === "1"; } catch {}
    if (seen || reducedMotion()) {
      el.hidden = true; boot();
      const id = setTimeout(done, 500);
      return () => clearTimeout(id);
    }

    const lines = gsap.utils.toArray<HTMLElement>(".bl", el);
    const bar = el.querySelector<HTMLElement>(".bbar i")!;
    const tl = gsap.timeline({
      onComplete: () => { try { sessionStorage.setItem("intro", "1"); } catch {} el.hidden = true; },
    });
    tlRef.current = tl;
    lines.forEach((ln, i) => {
      const text = ln.dataset.t!;
      tl.to({ n: 0 }, {
        n: text.length, duration: 0.03 * text.length, ease: "none",
        onUpdate() { ln.textContent = text.slice(0, Math.round(this.targets()[0].n)); },
      }, i === 0 ? 0.3 : ">0.08")
        .to(bar, { scaleX: (i + 1) / lines.length, duration: 0.35, ease: "power2.out" }, "<");
      tl.set(ln, { className: "bl ok" });
    });
    // Power on: the panel fades, the blast doors part, the hall lights up behind them.
    tl.add(boot, "+=0.25")
      .to(el.querySelector(".bpanel"), { opacity: 0, y: -12, duration: 0.4, ease: "power2.in" }, "<")
      .to(el.querySelectorAll(".bdoor"), { scaleY: 0, duration: 1.1, ease: "expo.inOut", stagger: 0.04 }, "<0.15")
      .add(done, "+=0.6");
    return () => { tl.kill(); };
  }, []);

  return (
    <div ref={root} className="intro">
      <div className="bdoor top" aria-hidden="true" />
      <div className="bdoor bottom" aria-hidden="true" />
      <div className="bpanel" aria-hidden="true">
        {LINES.map((t) => (
          <p key={t} className="bl" data-t={t} />
        ))}
        <div className="bbar"><i /></div>
      </div>
      <button className="skip" onClick={() => tlRef.current?.progress(1)}>
        Skip intro
      </button>
    </div>
  );
}

"use client";
import { useEffect, useRef } from "react";
import gsap from "gsap";
import { profile } from "@/content/profile";
import { intro, reducedMotion } from "./bus";

// Wireframe blocks the cursors "build" (x, y, w, h in % of the screen).
const BLOCKS = [
  [6, 5, 22, 4], [62, 5, 32, 4], [8, 22, 54, 14], [8, 40, 38, 3], [8, 46, 30, 3],
  [56, 22, 34, 40], [8, 56, 20, 26], [31, 56, 20, 26], [54, 68, 18, 14], [75, 68, 19, 14],
];
const JOBS = ["layout", "type", "grid", "3D", "shader", "motion", "colour", "records", "links", "contact"];

export default function Intro() {
  const root = useRef<HTMLDivElement>(null);
  const tlRef = useRef<gsap.core.Timeline | null>(null);

  useEffect(() => {
    let seen = false;
    try { seen = sessionStorage.getItem("intro") === "1"; } catch {}
    const el = root.current!;
    const done = () => { intro.done = true; window.dispatchEvent(new Event("intro:done")); };
    if (seen || reducedMotion()) { el.hidden = true; const id = setTimeout(done, 400); return () => clearTimeout(id); }

    const cursors = gsap.utils.toArray<HTMLElement>(".ic", el);
    const blocks = gsap.utils.toArray<HTMLElement>(".ib", el);
    const typed = el.querySelector<HTMLElement>(".it")!;
    const W = () => window.innerWidth / 100, H = () => window.innerHeight / 100;
    const name = profile.name;

    const tl = gsap.timeline({
      onComplete: () => { try { sessionStorage.setItem("intro", "1"); } catch {} el.hidden = true; done(); },
    });
    tlRef.current = tl;
    cursors.forEach((c, i) => {
      const [x, y, w, h] = BLOCKS[i];
      const fromX = (i % 2 ? 105 : -8) * W(), fromY = (10 + i * 8) * H();
      gsap.set(c, { x: fromX, y: fromY });
      const at = 0.15 + i * 0.07;
      tl.to(c, { x: x * W(), y: y * H(), duration: 0.45, ease: "power3.out" }, at)
        .fromTo(blocks[i], { scaleX: 0, scaleY: 0.04, opacity: 1 }, { scaleX: 1, duration: 0.4, ease: "power2.inOut" }, at + 0.45)
        .to(c, { x: (x + w) * W(), duration: 0.4, ease: "power2.inOut" }, at + 0.45)
        .to(blocks[i], { scaleY: 1, duration: 0.35, ease: "power2.out" }, at + 0.85)
        .to(c, { y: (y + h) * H(), duration: 0.35, ease: "power2.out" }, at + 0.85);
    });
    // The "type" cursor writes the name into the big headline block.
    tl.to({ n: 0 }, {
      n: name.length, duration: 0.9, ease: "none",
      onUpdate() { typed.textContent = name.slice(0, Math.round(this.targets()[0].n)); },
    }, 1.35);
    // Everyone converges, the scaffold folds away, the blob takes over.
    tl.to(cursors, { x: 50 * W(), y: 48 * H(), duration: 0.5, ease: "expo.in", stagger: 0.02 }, 2.55)
      .to(blocks, { scale: 0, opacity: 0, duration: 0.45, ease: "expo.in", stagger: 0.015 }, 2.55)
      .to(typed, { opacity: 0, duration: 0.3 }, 2.7)
      .to(cursors, { scale: 0, opacity: 0, duration: 0.2 }, 3.05)
      .to(el, { opacity: 0, duration: 0.45, ease: "power2.out" }, 3.1);

    return () => { tl.kill(); };
  }, []);

  return (
    <div ref={root} className="intro">
      {BLOCKS.map(([x, y, w, h], i) => (
        <div key={i} aria-hidden="true" className="ib" style={{ left: `${x}%`, top: `${y}%`, width: `${w}%`, height: `${h}%` }}>
          {i === 2 && <span className="it" />}
        </div>
      ))}
      {JOBS.map((j) => (
        <div key={j} aria-hidden="true" className="ic">
          <svg width="18" height="22" viewBox="0 0 18 22"><path d="M1 1l15 12-7 1-4 7z" /></svg>
          <span>{j}</span>
        </div>
      ))}
      <button className="skip" onClick={() => tlRef.current?.progress(1)}>
        Skip intro
      </button>
    </div>
  );
}

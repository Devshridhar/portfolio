"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import Link from "next/link";
import Lenis from "lenis";
import Chat from "./Chat";
import World from "./World";
import { profile, rooms } from "@/content/profile";
import { lines } from "@/content/lines";
import { FLOORS, S, reducedMotion } from "@/world/state";
import { blip, say, setSound, soundOn } from "@/world/voice";

const FLOOR_NO = ["R", "5", "4", "3", "2", "G"];
const smooth = (k: number) => { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); };

export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const index = Math.max(0, FLOORS.indexOf(path as (typeof FLOORS)[number]));
  const [chat, setChat] = useState(false);
  const [sound, setSoundState] = useState(false);
  const [cores, setCores] = useState(0);
  const [lift, setLift] = useState(index);
  const lenis = useRef<Lenis | null>(null);
  const greeted = useRef(new Set<number>([index]));

  useEffect(() => {
    const onSound = () => setSoundState(soundOn());
    const onCores = () => setCores(S.cores.filter(Boolean).length);
    window.addEventListener("sound", onSound);
    window.addEventListener("cores", onCores);
    if (reducedMotion()) return () => { window.removeEventListener("sound", onSound); window.removeEventListener("cores", onCores); };
    const l = new Lenis({ lerp: 0.11, autoRaf: true });
    lenis.current = l;
    return () => { l.destroy(); window.removeEventListener("sound", onSound); window.removeEventListener("cores", onCores); };
  }, []);

  // Scrolling moves the camera: down the building on the front page, across the room on the others.
  useEffect(() => {
    lenis.current?.scrollTo(0, { immediate: true, force: true });
    window.scrollTo(0, 0);
    S.focus = ""; S.mood = "calm";
    const home = path === "/";
    const stops = home ? [...document.querySelectorAll<HTMLElement>("[data-stop]")] : [];
    const targets = home ? [] : [...document.querySelectorAll<HTMLElement>("[data-focus]")];
    let shown = -1;
    const arrive = (n: number) => {
      setLift(n);
      document.documentElement.dataset.floor = String(n);
      if (greeted.current.has(n) || !S.ready) return;
      greeted.current.add(n);
      say(lines[FLOORS[n] as keyof typeof lines] ?? lines.back);
    };
    const read = () => {
      const vh = innerHeight, phone = innerWidth < 800;
      if (home) {
        let f = 0;
        stops.forEach((el, i) => { const k = smooth((vh * 0.95 - el.getBoundingClientRect().top) / (vh * 0.75)); if (k > 0) f = i + k; });
        S.floor = Math.min(5, f);
        S.panel = Math.min(1, f) * (phone ? 0.42 : 0.34);
      } else {
        S.floor = index;
        S.panel = phone ? 0.5 : 0.5;
        S.drift = Math.min(1, scrollY / Math.max(1, document.documentElement.scrollHeight - vh));
        const line = phone ? vh * 0.72 : vh * 0.42;
        let best = "", d = 1e9;
        for (const t of targets) { const r = t.getBoundingClientRect(), k = Math.abs(r.top + r.height / 2 - line); if (k < d) { d = k; best = t.dataset.focus!; } }
        S.focus = scrollY > 40 && d < vh * 0.4 ? best : "";
      }
      const n = Math.round(S.floor);
      if (n !== shown) { shown = n; arrive(n); }
    };
    read();
    addEventListener("scroll", read, { passive: true });
    addEventListener("resize", read);
    return () => { removeEventListener("scroll", read); removeEventListener("resize", read); };
  }, [path, index]);

  // Rest on something with a story and Zari tells it.
  useEffect(() => {
    let t: ReturnType<typeof setTimeout>, last = "";
    const over = (e: Event) => {
      const el = (e.target as HTMLElement).closest?.("[data-guide]") as HTMLElement | null;
      clearTimeout(t);
      const line = el?.dataset.guide;
      if (!line || line === last) return;
      t = setTimeout(() => { if (S.talking || document.querySelector(".chat")) return; last = line; if (el!.dataset.focus) S.focus = el!.dataset.focus; say(line); }, 550);
    };
    document.addEventListener("pointerover", over);
    return () => { document.removeEventListener("pointerover", over); clearTimeout(t); };
  }, []);

  return (
    <>
      <World onZari={() => { setChat((c) => !c); blip("tick"); }} />
      <a className="skip" href="#content">Skip to content</a>
      <header className="top">
        <Link href="/" className="brand" data-piece>{profile.name}</Link>
        <div className="top-right" data-piece>
          <span className="cores" data-full={cores === 5} title="Data cores found. One is hidden on every floor">
            {[0, 1, 2, 3, 4].map((i) => <i key={i} data-on={i < cores} aria-hidden="true" />)}
            <span className="sr">{cores} of 5 data cores found</span>
          </span>
          <button className="sound" aria-pressed={sound} onClick={async () => { await setSound(!sound); if (!sound) say(lines.ask); }}>
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
              <path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z" strokeLinejoin="round" />
              {sound ? <path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11" strokeLinecap="round" /> : <path d="m16 9.5 5 5m0-5-5 5" strokeLinecap="round" />}
            </svg>
            {sound ? "Sound on" : "Sound off"}
          </button>
          <a className="btn solid small" href={`mailto:${profile.email}`}>Email me</a>
        </div>
      </header>
      <nav className="lift" data-piece aria-label="Floors">
        {[{ href: "/", title: "Roof" }, ...rooms].map((r, i) => (
          <Link key={r.href} href={r.href} aria-current={path === r.href ? "page" : undefined} data-here={lift === i} onClick={() => blip("lift")}>
            <b aria-hidden="true">{FLOOR_NO[i]}</b><span>{r.title}</span>
          </Link>
        ))}
        <i className="lift-car" style={{ "--at": lift } as React.CSSProperties} aria-hidden="true" />
      </nav>
      {!chat && <button className="ask" data-piece onClick={() => { setChat(true); blip("tick"); }}><i aria-hidden="true" /><span>Ask Zari</span></button>}
      <main id="content" key={path} data-room={path !== "/"}>{children}</main>
      {chat && <Chat home={path === "/"} onClose={() => setChat(false)} />}
    </>
  );
}

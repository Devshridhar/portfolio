"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { records, work, education, skills } from "@/content/profile";
import { lines } from "@/content/lines";
import { S, gesture, loadCores, saveCore, setFocus, setMood } from "@/world/state";
import { blip, say } from "@/world/voice";
import type { Marker } from "@/world/engine";

const items = records.flatMap((w) => w.items);
const NAMES: Record<string, string> = {
  ...Object.fromEntries(items.map((i) => [i.id, i.title])),
  ...Object.fromEntries(work.map((w) => [w.id, w.org.split(" ×")[0]])),
  ...Object.fromEntries(education.map((e) => [e.id, e.school])),
  ...Object.fromEntries(skills.map((s) => [s.id, s.name])),
  "startup-pitchfest": "Startup Pitchfest", "founders-on-the-loose": "Founders on the Loose",
  email: "Email", links: "Profiles",
};
const TEXTURES = { ...Object.fromEntries(items.filter((i) => i.image).map((i) => [i.id, `/_next/image?url=${encodeURIComponent(i.image!)}&w=640&q=75`])), "school-medal": "/exhibits/medal-face.webp" };
const IDS = [...Object.keys(NAMES), ...[0, 1, 2, 3, 4].map((i) => `core-${i}`)];

/** The canvas, the markers pinned to objects in it, and Zari's click area and speech bubble. */
export default function World({ onZari }: { onZari: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const layer = useRef<HTMLDivElement>(null);
  const hit = useRef<HTMLButtonElement>(null);
  const bubble = useRef<HTMLParagraphElement>(null);
  const [progress, setProgress] = useState(0);
  const [ready, setReady] = useState(false);
  const [building, setBuilding] = useState(false), [built, setBuilt] = useState(false);
  const [text, setText] = useState(""), [shown, setShown] = useState(false);
  const path = usePathname();
  const rooms = path !== "/";

  useEffect(() => {
    loadCores();
    window.dispatchEvent(new Event("cores"));
    const root = document.documentElement;
    // The page's parts stay hidden for the bots to carry in; the script in layout.tsx shows them anyway after 6 seconds.
    const open = () => { delete root.dataset.intro; setBuilding(false); };
    let world: { dispose: () => void } | null = null, gone = false;
    const els = new Map([...layer.current!.children].map((e) => [(e as HTMLElement).dataset.id!, e as HTMLElement]));
    const onFrame = (ms: Marker[], z: { x: number; y: number; h: number }) => {
      const live = new Set<string>();
      const free = innerWidth < 800 ? innerWidth : innerWidth * (1 - Math.max(0, S.panel));
      for (const m of ms) {
        const el = els.get(m.id);
        if (!el || !m.show || m.x > free - 12) continue;
        if (m.id.startsWith("core-") && S.cores[+m.id.slice(5)]) continue;
        live.add(m.id);
        el.style.transform = `translate(${m.x.toFixed(1)}px,${m.y.toFixed(1)}px)`;
      }
      for (const [id, el] of els) { const v = live.has(id); if ((el.style.visibility === "visible") !== v) el.style.visibility = v ? "visible" : "hidden"; }
      const w = z.h * 0.62;
      if (hit.current) { hit.current.style.transform = `translate(${(z.x - w / 2).toFixed(1)}px,${z.y.toFixed(1)}px)`; hit.current.style.width = `${w}px`; hit.current.style.height = `${z.h}px`; }
      if (bubble.current) {
        // On the roof the bubble sits above Zari, clear of the billboard on his right (left of him on a phone); inside, beside him, so it never covers the room.
        const words = bubble.current.children, upto = Math.ceil(S.said * words.length);
        for (let i = 0; i < words.length; i++) { const q = i < upto ? "" : "0"; if ((words[i] as HTMLElement).style.opacity !== q) (words[i] as HTMLElement).style.opacity = q; }
        bubble.current.dataset.fly = String(S.flying);
        const el = bubble.current, phone = innerWidth < 800, roof = S.floor <= 0.5, side = roof ? (phone ? "left" : "top") : "right";
        el.style.maxWidth = side === "left" ? `${Math.max(150, z.x - w / 2 - 34)}px` : side === "right" ? `${Math.max(150, Math.min(340, free - z.x - w / 2 - 30))}px` : "";
        const bw = el.offsetWidth, bh = el.offsetHeight;
        const x = side === "left" ? z.x - w / 2 - bw - 14 : side === "right" ? Math.min(free - bw - 16, z.x + w / 2 + 14) : Math.max(16, Math.min(free - bw - 16, z.x - bw + 56));
        const y = side === "top" ? Math.max(76, z.y - bh - 14) : Math.min(z.y + z.h * 0.16, phone ? innerHeight * 0.53 - bh : 1e4);
        // On a phone the page slides over the room, so the bubble steps aside with it.
        el.dataset.away = String(phone && document.documentElement.scrollTop > innerHeight * 0.25 && !!document.querySelector(".panel"));
        el.dataset.side = side;
        el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
        el.style.setProperty("--tail", `${Math.max(18, Math.min(bw - 18, z.x - x)).toFixed(0)}px`);
      }
    };
    import("@/world/engine").then(({ createWorld }) => {
      if (gone) return;
      try { world = createWorld(canvas.current!, { onProgress: (k) => { if (k < 0) open(); setProgress(k); }, onReady: () => { root.dataset.world = "on"; setReady(true); setBuilding(root.dataset.intro === "on"); }, onBuilt: () => { open(); setBuilt(true); }, onFrame, textures: TEXTURES }); }
      catch { open(); setProgress(-1); }
    }).catch(() => { open(); setProgress(-1); });
    return () => { gone = true; world?.dispose(); };
  }, []);

  useEffect(() => {
    if (!built) return;
    const t = setTimeout(() => { gesture("wave"); if (!S.talking) say(path === "/" ? lines.start : lines[path as keyof typeof lines] ?? lines.back); }, 700);
    return () => clearTimeout(t);
    // Greets once, when the world first stands.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [built]);

  useEffect(() => {
    let t: ReturnType<typeof setTimeout>;
    const on = (e: Event) => { const s = (e as CustomEvent<string>).detail; setText(s); setShown(true); clearTimeout(t); t = setTimeout(() => setShown(false), 3600 + s.length * 68); };
    window.addEventListener("zari:caption", on);
    return () => { window.removeEventListener("zari:caption", on); clearTimeout(t); };
  }, []);

  const pick = (id: string) => {
    if (id.startsWith("core-")) {
      saveCore(+id.slice(5)); blip("core"); gesture("cheer"); setMood("happy");
      const all = S.cores.every(Boolean);
      say(all ? lines.allCores : lines.core).then(() => setMood("calm"));
      return;
    }
    blip("tick");
    const el = document.getElementById(id);
    el?.scrollIntoView({ behavior: "smooth", block: "center" });
    setFocus(id); gesture("point");
    const guide = el?.dataset.guide; if (guide) say(guide);
    el?.classList.remove("ping"); void el?.offsetWidth; el?.classList.add("ping");
  };

  return (
    <>
      <canvas ref={canvas} className="world" data-on={ready} aria-hidden="true" />
      {!ready && progress >= 0 && <p className="loading" role="status"><span style={{ transform: `scaleX(${progress})` }} />{path === "/" ? "Calling the build crew" : "Powering up the museum"}</p>}
      {building && <button className="btn ghost small skip-intro">Skip</button>}
      <div ref={layer} className="markers" data-on={rooms}>
        {IDS.map((id) => (
          <button key={id} data-id={id} className={id.startsWith("core-") ? "marker core" : "marker"} style={{ visibility: "hidden" }} onClick={() => pick(id)}>
            <i aria-hidden="true" /><span>{NAMES[id] ?? "Data core"}</span>
          </button>
        ))}
      </div>
      <button ref={hit} className="zari-hit" onClick={onZari} aria-label="Talk to Zari, the guide" hidden={!built} />
      <p ref={bubble} className="bubble" data-on={shown && ready} aria-live="polite">{text.split(" ").map((w, i) => <span key={i + w}>{w} </span>)}</p>
    </>
  );
}


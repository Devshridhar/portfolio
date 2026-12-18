"use client";
import { useEffect, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";
import Blob from "./Blob";
import Guide from "./Guide";
import Intro from "./Intro";
import Scene from "./Scene";
import { profile, rooms } from "@/content/profile";
import { reducedMotion, say } from "./bus";

gsap.registerPlugin(ScrollTrigger);

export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const curtain = useRef<HTMLDivElement>(null);
  const lenisRef = useRef<Lenis | null>(null);

  // Smooth scroll, driving ScrollTrigger.
  useEffect(() => {
    if (reducedMotion()) return;
    const lenis = new Lenis({ lerp: 0.09 });
    lenisRef.current = lenis;
    lenis.on("scroll", ScrollTrigger.update);
    const tick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);
    return () => {
      gsap.ticker.remove(tick);
      lenis.destroy();
    };
  }, []);

  // New room: jump to top, lift the curtain.
  useEffect(() => {
    lenisRef.current?.scrollTo(0, { immediate: true });
    window.scrollTo(0, 0);
    if (curtain.current)
      gsap.to(curtain.current, { yPercent: -100, duration: reducedMotion() ? 0 : 0.45, ease: "power3.inOut", delay: 0.05 });
  }, [path]);

  // Room links drop the curtain before navigating.
  const go = (e: React.MouseEvent<HTMLAnchorElement>, href: string) => {
    if (href === path || e.metaKey || e.ctrlKey || reducedMotion()) return;
    e.preventDefault();
    gsap.fromTo(
      curtain.current,
      { yPercent: 100 },
      { yPercent: 0, duration: 0.35, ease: "power3.in", onComplete: () => router.push(href) },
    );
  };

  return (
    <>
      <Scene />
      <Intro />
      <header className="nav">
        <Link href="/" className="brand" onClick={(e) => go(e, "/")}>
          <span className="brand-full">{profile.name}</span>
          <span className="brand-short" aria-label={profile.name}>DD</span>
        </Link>
        <nav aria-label="Rooms">
          {rooms.map((r) => (
            <Link
              key={r.href}
              href={r.href}
              aria-current={path === r.href ? "page" : undefined}
              onClick={(e) => go(e, r.href)}
              onMouseEnter={() => say(r.line)}
            >
              {r.title}
            </Link>
          ))}
        </nav>
      </header>
      <main key={path}>{children}</main>
      <footer className="foot">
        <div>
          <p className="foot-name">{profile.name}</p>
          <a href={`mailto:${profile.email}`}>{profile.email}</a>
        </div>
        <ul>
          {profile.links.map((l) => (
            <li key={l.href}>
              <a href={l.href} target="_blank" rel="noreferrer">
                {l.label}
              </a>
            </li>
          ))}
        </ul>
      </footer>
      <Blob />
      <Guide />
      <div ref={curtain} className="curtain" aria-hidden="true">
        <span />
      </div>
    </>
  );
}

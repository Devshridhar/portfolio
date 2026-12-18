import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { reducedMotion, setBlobMode } from "./bus";

// Wires up every data-a="…" element in a freshly mounted room. Returns cleanup.
export function animateRoom(root: HTMLElement) {
  const hero = root.querySelector<HTMLElement>('[data-a="hero"]');
  setBlobMode(hero ? "hero" : "dock");

  if (reducedMotion()) {
    root.querySelectorAll('[data-a="case"]').forEach((c) => c.classList.add("lit"));
    if (hero) {
      const st = ScrollTrigger.create({ trigger: hero, start: "top top", end: "35% top",
        onLeave: () => setBlobMode("dock"), onEnterBack: () => setBlobMode("hero") });
      return () => st.kill();
    }
    return () => {};
  }

  const ctx = gsap.context(() => {
    // Titles: letters tumble up into place.
    root.querySelectorAll<HTMLElement>('[data-a="title"]').forEach((el) => {
      gsap.from(el.querySelectorAll(".ch"), {
        yPercent: 120, rotateX: -90, opacity: 0, duration: 0.9, ease: "expo.out", stagger: 0.022,
        scrollTrigger: { trigger: el, start: "top 88%" },
      });
    });

    gsap.utils.toArray<HTMLElement>('[data-a="rise"]').forEach((el) =>
      gsap.from(el, { y: 50, opacity: 0, duration: 1, ease: "power3.out", scrollTrigger: { trigger: el, start: "top 90%" } }),
    );

    // Glass cases switch their spotlight on as they arrive.
    gsap.utils.toArray<HTMLElement>('[data-a="case"]').forEach((el, i) =>
      ScrollTrigger.create({
        trigger: el, start: "top 85%", once: true,
        onEnter: () => setTimeout(() => el.classList.add("lit"), (i % 3) * 120),
      }),
    );

    // Timeline spines draw as you scroll.
    gsap.utils.toArray<HTMLElement>('[data-a="draw"]').forEach((el) =>
      gsap.fromTo(el, { scaleY: 0 }, { scaleY: 1, ease: "none",
        scrollTrigger: { trigger: el.parentElement, start: "top 70%", end: "bottom 60%", scrub: true } }),
    );

    // Things that drift at their own speed.
    gsap.utils.toArray<HTMLElement>("[data-speed]").forEach((el) =>
      gsap.to(el, { y: () => -window.innerHeight * Number(el.dataset.speed), ease: "none",
        scrollTrigger: { trigger: el, start: "top bottom", end: "bottom top", scrub: true } }),
    );

    // Horizontal gallery: pin the section, scroll the track sideways.
    gsap.utils.toArray<HTMLElement>('[data-a="track"]').forEach((track) => {
      const dist = () => Math.max(0, track.scrollWidth - window.innerWidth + 48);
      gsap.to(track, { x: () => -dist(), ease: "none",
        scrollTrigger: { trigger: track.parentElement, start: "top top", end: () => `+=${dist()}`,
          pin: true, scrub: 0.6, invalidateOnRefresh: true } });
    });

    if (hero) {
      // Scrolling off the hero sends the blob to its corner and pulls the name apart.
      ScrollTrigger.create({ trigger: hero, start: "top top", end: "35% top",
        onLeave: () => setBlobMode("dock"), onEnterBack: () => setBlobMode("hero") });
      gsap.to(hero.querySelector(".hero-name"), { letterSpacing: "0.35em", opacity: 0, ease: "none",
        scrollTrigger: { trigger: hero, start: "top top", end: "bottom top", scrub: true } });
    }
  }, root);

  requestAnimationFrame(() => ScrollTrigger.refresh());
  return () => ctx.revert();
}

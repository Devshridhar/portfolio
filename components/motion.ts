import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { onIntroDone, reducedMotion, setBlobMode } from "./bus";

// Wires up every data-a="…" element in a freshly mounted room. Returns cleanup.
export function animateRoom(root: HTMLElement) {
  const hero = root.querySelector<HTMLElement>('[data-a="hero"]');
  setBlobMode(hero ? "hero" : "dock");

  if (reducedMotion()) {
    root.querySelectorAll('[data-a="case-in"] .case, [data-a="case"]').forEach((c) => c.classList.add("lit"));
    if (hero) {
      const st = ScrollTrigger.create({ trigger: hero, start: "top top", end: "35% top",
        onLeave: () => setBlobMode("dock"), onEnterBack: () => setBlobMode("hero") });
      return () => st.kill();
    }
    return () => {};
  }

  let offIntro = () => {};
  const narrow = window.matchMedia("(max-width: 700px)").matches;
  const ctx = gsap.context(() => {
    // Titles: letters tumble up into place, one after another.
    root.querySelectorAll<HTMLElement>('[data-a="title"]').forEach((el) => {
      if (hero?.contains(el)) return; // the hero name waits for the intro
      gsap.from(el.querySelectorAll(".ch"), {
        yPercent: 120, rotateX: -90, opacity: 0, duration: 1, ease: "expo.out", stagger: 0.035,
        scrollTrigger: { trigger: el, start: "top 85%" },
      });
    });

    // Paragraphs and blocks: rise out of a blur.
    gsap.utils.toArray<HTMLElement>('[data-a="rise"]').forEach((el) =>
      gsap.from(el, { y: 90, opacity: 0, filter: "blur(10px)", duration: 1.2, ease: "power4.out",
        scrollTrigger: { trigger: el, start: "top 92%" } }),
    );

    // Glass cases swing up from the floor as you scroll, then switch their light on.
    gsap.utils.toArray<HTMLElement>('[data-a="case-in"]').forEach((el) => {
      gsap.fromTo(el, { rotateX: narrow ? 0 : 30, y: narrow ? 60 : 110, scale: 0.92, opacity: 0.8, transformPerspective: 1000, transformOrigin: "50% 100%" },
        { rotateX: 0, y: 0, scale: 1, opacity: 1, ease: "none",
          scrollTrigger: { trigger: el, start: "top bottom", end: "top 75%", scrub: 0.6 } });
      ScrollTrigger.create({ trigger: el, start: "top 80%", once: true,
        onEnter: () => el.querySelector(".case")?.classList.add("lit") });
    });
    gsap.utils.toArray<HTMLElement>('[data-a="case"]').forEach((el, i) => {
      gsap.from(el, { y: 120, rotate: i % 2 ? 4 : -4, opacity: 0, duration: 1.2, ease: "expo.out", delay: (i % 4) * 0.1,
        scrollTrigger: { trigger: el, start: "top 90%" } });
      ScrollTrigger.create({ trigger: el, start: "top 80%", once: true,
        onEnter: () => setTimeout(() => el.classList.add("lit"), 300 + (i % 4) * 150) });
    });

    // Rows that wipe in from the left.
    gsap.utils.toArray<HTMLElement>('[data-a="wipe"]').forEach((el, i) =>
      gsap.fromTo(el, { clipPath: "inset(0 100% 0 0)", x: -80 },
        { clipPath: "inset(0 0% 0 0)", x: 0, duration: 1.3, ease: "expo.inOut", delay: i * 0.12,
          scrollTrigger: { trigger: el, start: "top 88%" } }),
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

    // Horizontal gallery: pin the section, scroll the track sideways, doors lean as they pass.
    if (!narrow) gsap.utils.toArray<HTMLElement>('[data-a="track"]').forEach((track) => {
      const dist = () => Math.max(0, track.scrollWidth - window.innerWidth + 48);
      const move = gsap.to(track, { x: () => -dist(), ease: "none",
        scrollTrigger: { trigger: track.parentElement, start: "top top", end: () => `+=${dist() + window.innerHeight * 0.3}`,
          pin: true, scrub: 0.6, invalidateOnRefresh: true } });
      track.querySelectorAll<HTMLElement>(".door").forEach((d) =>
        gsap.fromTo(d, { rotateY: -28, scale: 0.88, opacity: 0.4, transformPerspective: 900 },
          { rotateY: 0, scale: 1, opacity: 1, ease: "none",
            scrollTrigger: { trigger: d, containerAnimation: move, start: "left 100%", end: "left 55%", scrub: true } }),
      );
    });

    if (hero) {
      // After the intro: the name tumbles in, then the roles and cue fade up.
      const enter = () =>
        gsap.timeline()
          .fromTo(hero.querySelectorAll(".hero-name .ch"), { yPercent: 130, rotateX: -100, opacity: 0 },
            { yPercent: 0, rotateX: 0, opacity: 1, duration: 1.2, ease: "expo.out", stagger: 0.05 })
          .fromTo(hero.querySelectorAll(".hero-roles, .hero-cue"), { y: 30, opacity: 0 },
            { y: 0, opacity: 1, duration: 0.9, ease: "power3.out", stagger: 0.15 }, "-=0.7");
      gsap.set(hero.querySelectorAll(".hero-name .ch, .hero-roles, .hero-cue"), { opacity: 0 });
      offIntro = onIntroDone(() => { enter(); });

      // Scrolling off the hero sends the blob to its corner and pulls the name apart.
      ScrollTrigger.create({ trigger: hero, start: "top top", end: "30% top",
        onLeave: () => setBlobMode("dock"), onEnterBack: () => setBlobMode("hero") });
      gsap.to(hero.querySelector(".hero-name"), { letterSpacing: "0.3em", yPercent: -60, opacity: 0, ease: "none",
        scrollTrigger: { trigger: hero, start: "top top", end: "bottom top", scrub: true } });
    }
  }, root);

  requestAnimationFrame(() => ScrollTrigger.refresh());
  return () => { offIntro(); ctx.revert(); };
}

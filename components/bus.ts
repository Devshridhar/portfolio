// Tiny event bus between page content and the persistent guide.
export type BlobMode = "hero" | "dock";

export const say = (text: string) => window.dispatchEvent(new CustomEvent("guide:say", { detail: text }));
export const setBlobMode = (mode: BlobMode) => window.dispatchEvent(new CustomEvent("blob:mode", { detail: mode }));
export const reducedMotion = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Set once the opening has finished (or was skipped) in this page session.
export const intro = { done: false };
export const onIntroDone = (fn: () => void) => {
  if (intro.done) { fn(); return () => {}; }
  window.addEventListener("intro:done", fn, { once: true });
  return () => window.removeEventListener("intro:done", fn);
};

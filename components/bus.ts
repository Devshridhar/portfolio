// Tiny event bus between page content and the persistent guide.
export type BlobMode = "hero" | "dock";

export const say = (text: string) => window.dispatchEvent(new CustomEvent("guide:say", { detail: text }));
export const setBlobMode = (mode: BlobMode) => window.dispatchEvent(new CustomEvent("blob:mode", { detail: mode }));
export const reducedMotion = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

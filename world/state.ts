// Shared between the page (React) and the 3D world, which reads it every frame.
export type Mood = "calm" | "happy" | "think" | "alert";
export const FLOORS = ["/", "/about", "/work", "/skills", "/records", "/contact"] as const;

export const S = {
  floor: 0,             // where the camera should be: 0 = roof, 1 to 5 = floors, fractions in between
  drift: 0,             // 0 to 1, how far down a room page the visitor has scrolled
  panel: 0,             // share of the screen covered by the reading panel, so the camera can frame around it
  focus: "",            // id of the object the camera leans towards
  level: 0,             // loudness of Zari's voice, 0 to 1
  talking: false,
  said: 1,              // how much of the current line has been spoken, 0 to 1
  sound: "",            // the letter being mouthed when there is no recording
  flying: false,        // Zari is between two places: he lands before he speaks
  mood: "calm" as Mood,
  gesture: "" as "" | "wave" | "point" | "cheer",
  gestureAt: 0,
  cores: [false, false, false, false, false],
  ready: false,
};

const KEY = "cores";
export const loadCores = () => {
  try { const c = JSON.parse(localStorage.getItem(KEY) ?? "null"); if (Array.isArray(c) && c.length === 5) S.cores = c.map(Boolean); } catch {}
};
export const saveCore = (i: number) => {
  S.cores[i] = true;
  try { localStorage.setItem(KEY, JSON.stringify(S.cores)); } catch {}
  window.dispatchEvent(new Event("cores"));
};
export const gesture = (g: typeof S.gesture) => { S.gesture = g; S.gestureAt = performance.now(); };
export const setMood = (m: Mood) => { S.mood = m; };
export const setFocus = (id: string) => { S.focus = id; };
export const reducedMotion = () => typeof window !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;

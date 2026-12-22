"use client";
import { lines } from "@/content/lines";
import { gesture } from "@/world/state";
import { say, setSound } from "@/world/voice";

/** Turns sound on (browsers need a click for that), lets Zari greet you, then starts the ride down. */
export default function Start() {
  return (
    <button className="btn solid" onClick={async () => {
      await setSound(true);
      gesture("wave");
      const y = scrollY;
      await say(lines.start);
      if (Math.abs(scrollY - y) < 40) document.querySelector("[data-stop='1']")?.scrollIntoView({ behavior: "smooth", block: "center" });
    }}>
      Start the tour with sound
    </button>
  );
}

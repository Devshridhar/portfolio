import Link from "next/link";
import Start from "@/components/Start";
import { education, profile, records, rooms, skills, work } from "@/content/profile";

const all = records.flatMap((w) => w.items);
const [wq, ev] = work;

// What each floor's card says on the way down.
const floors: Record<string, { facts: string[] }> = {
  "/about": { facts: education.map((e) => `${e.school}: ${e.detail}`) },
  "/work": { facts: [`${wq.role}, ${wq.org}`, `${ev.role}, ${ev.org}`, "Organising team for two E-Cell events"] },
  "/skills": { facts: skills.map((s) => s.name) },
  "/records": { facts: ["CodeSprint 2026: Top 500 of 15,000+", "WorldQuant Challenge: Gold, Silver and Bronze", `${all.length} certificates and medals in total`] },
  "/contact": { facts: [profile.email, profile.links.map((l) => l.label).join(", ")] },
};

export default function Home() {
  return (
    <>
      <section className="hero">
        <h1>{profile.name}</h1>
        <p data-piece>
          Research Consultant at WorldQuant (Expert level) and CMO at East Vest. B.Tech CS &amp; AI student who designs
          and builds for the web. Open to full-time roles.
        </p>
        <div className="actions" data-piece>
          <Start />
          <Link className="btn ghost" href="/work">See my work</Link>
        </div>
        <p className="cue" data-piece>Scroll to ride down through the museum</p>
      </section>
      {rooms.map((r, i) => (
        <section key={r.href} className="stop" data-stop={i + 1}>
          <div className="card">
            <h2>{r.title}</h2>
            <ul>{floors[r.href].facts.map((f) => <li key={f}>{f}</li>)}</ul>
            <Link className="btn solid" href={r.href}>{r.href === "/contact" ? "Get in touch" : `Enter ${r.title}`}</Link>
          </div>
        </section>
      ))}
    </>
  );
}

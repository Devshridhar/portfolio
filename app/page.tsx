import Room from "@/components/Room";
import Title from "@/components/Title";
import Link from "next/link";
import Exhibit from "@/components/Exhibit";
import { education, profile, records, rooms, skills, work } from "@/content/profile";

const all = records.flatMap((w) => w.items);
const highlights = ["worldquant-gold", "codesprint", "tug-of-war"].map((id) => all.find((i) => i.id === id)!).filter(Boolean);
const counts: Record<string, string> = {
  "/about": `${education.length} schools`,
  "/work": `${work.length} roles`,
  "/skills": `${skills.length} skills`,
  "/records": `${all.length} pieces`,
  "/contact": `${profile.links.length} profiles + email`,
};

export default function Home() {
  return (
    <Room>
      <section className="hero" data-a="hero" data-guide={`Hello. I'm the guide. Welcome to the museum of ${profile.name}.`}>
        <Title as="h1" className="hero-name">{profile.name}</Title>
        <p className="hero-pitch hero-roles">
          Research Consultant at WorldQuant (Expert level) and CMO at East Vest. B.Tech CS &amp; AI student who designs
          and builds for the web. Open to full-time roles.
        </p>
        <div className="hero-actions hero-roles">
          <a className="btn solid" href={`mailto:${profile.email}`}>Email me</a>
          <Link className="btn ghost" href="/records">See the awards</Link>
        </div>
        <p className="hero-cue">Scroll to enter the museum</p>
      </section>

      <section className="room now">
        <Title as="h2">Right now</Title>
        <div className="now-list">
          {work.slice(0, 2).map((w) => (
            <Link key={w.id} href="/work" className="now-item" data-a="wipe" data-guide={w.guide}>
              <span className="now-role">{w.role}</span>
              <span className="now-org">{w.org}</span>
              <span className="now-when">{w.when}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="room">
        <Title as="h2">Highlights</Title>
        <p className="room-intro" data-a="rise">Three cases from the Awards room. Click a case to open it.</p>
        <div className="cases three">
          {highlights.map((f, i) => (
            <Exhibit key={f.id} item={f} big={i === 0} />
          ))}
        </div>
      </section>

      <section className="gallery">
        <h2 className="section-title gallery-title">The rooms</h2>
        <div className="track" data-a="track">
          {rooms.map((r) => (
            <Link key={r.href} href={r.href} className="door" data-guide={r.line}>
              <span className="door-count">{counts[r.href]}</span>
              <span className="door-t">{r.title}</span>
              <span className="door-l">{r.line}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="room ask">
        <Title as="h2">Say hello</Title>
        <p className="room-intro" data-a="rise">{profile.goals}</p>
        <div data-a="rise">
          <a className="big-link" href={`mailto:${profile.email}`} data-guide="Email goes straight to Devshri.">
            {profile.email}
          </a>
          <p className="ask-more">
            Or ask the guide in the corner anything about Devshri. <Link href="/contact">All contact options</Link>
          </p>
        </div>
      </section>
    </Room>
  );
}

import Room from "@/components/Room";
import Title from "@/components/Title";
import type { Metadata } from "next";
import Link from "next/link";
import { records, work } from "@/content/profile";

export const metadata: Metadata = { title: "Work" };

const ladder = records.find((w) => w.id === "achievements")!.items.filter((i) => i.id.startsWith("worldquant")).reverse();
const job = work.find((w) => w.id === "worldquant")!;

export default function Work() {
  return (
    <Room>
      <section className="room first">
        <Title as="h1">Work</Title>
        <p className="lead" data-a="rise">Where I spend my time now, newest first.</p>
      </section>

      <section className="room">
        <div className="timeline">
          <span className="spine" data-a="draw" aria-hidden="true" />
          <ol>
          {work.map((w) => (
            <li key={w.id} className="stop job" data-a="rise" data-guide={w.guide}>
              <span className="stop-when">{w.when}</span>
              <h2>{w.org}</h2>
              <p className="job-role">{w.role}</p>
              <p>{w.description}</p>
              {"link" in w && w.link && (
                <p><a className="inline-link" href={w.link.href} target="_blank" rel="noreferrer">{w.link.label}</a></p>
              )}
            </li>
          ))}
          </ol>
        </div>
      </section>

      <section className="room">
        <Title as="h2">The WorldQuant climb</Title>
        <p className="room-intro" data-a="rise">Three levels of the WorldQuant Challenge, then the job itself.</p>
        <div className="ladder">
          {ladder.map((l, i) => (
            <Link key={l.id} href="/records#achievements" className={`rung ${l.medal}`} data-a="rise" data-speed={0.04 * (i + 1)} data-guide={l.guide}>
              <span className="rung-tier">{l.medal}</span>
              <span className="rung-note">Challenge level</span>
            </Link>
          ))}
          <div className="rung job" data-a="rise" data-guide={job.guide}>
            <span className="rung-tier">Research Consultant</span>
            <span className="rung-note">{job.role.replace("Research Consultant, ", "")}, {job.when.toLowerCase()}</span>
          </div>
        </div>
      </section>
    </Room>
  );
}

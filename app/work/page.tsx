import type { Metadata } from "next";
import Link from "next/link";
import Next from "@/components/Next";
import { records, work } from "@/content/profile";

export const metadata: Metadata = { title: "Work" };

const ladder = records.find((w) => w.id === "achievements")!.items.filter((i) => i.id.startsWith("worldquant")).reverse();
const job = work.find((w) => w.id === "worldquant")!;

export default function Work() {
  return (
    <article className="panel">
      <h1>Work</h1>
      <p className="lead">Where I spend my time now, newest first.</p>
      <ol className="rows">
        {work.map((w) => (
          <li key={w.id} id={w.id} data-focus={w.id} data-guide={w.guide}>
            <h2>{w.org.replace("E-Cell", "E-\u2060Cell")}</h2>
            <p className="role">{w.role}</p>
            <p>{w.description}</p>
            {"link" in w && w.link && <p><a className="inline-link" href={w.link.href} target="_blank" rel="noreferrer">{w.link.label}</a></p>}
            <span className="when">{w.when}</span>
          </li>
        ))}
      </ol>
      <h2>The WorldQuant climb</h2>
      <p>Three levels of the WorldQuant Challenge, then the job itself.</p>
      <ol className="climb">
        {ladder.map((l) => (
          <li key={l.id} className={l.medal}><Link href="/records#achievements" data-guide={l.guide}><strong>{l.medal}</strong>Challenge level</Link></li>
        ))}
        <li className="job"><span><strong>Research Consultant</strong>{job.role.replace("Research Consultant, ", "")}, {job.when.replace("Since", "since")}</span></li>
      </ol>
      <Next from="/work" />
    </article>
  );
}

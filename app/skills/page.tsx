import type { Metadata } from "next";
import Next from "@/components/Next";
import { skills } from "@/content/profile";

export const metadata: Metadata = { title: "Skills" };

export default function Skills() {
  return (
    <article className="panel">
      <h1>Skills</h1>
      <p className="lead">Only what I&apos;m happy to be asked about in an interview.</p>
      <ul className="keys">
        {skills.map((s) => (
          <li key={s.id} id={s.id} data-focus={s.id} data-guide={s.guide}>
            <h2>{s.name}</h2>
            <p>{s.note}</p>
          </li>
        ))}
      </ul>
      <Next from="/skills" />
    </article>
  );
}

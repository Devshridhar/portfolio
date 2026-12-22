import type { Metadata } from "next";
import Next from "@/components/Next";
import { education, profile } from "@/content/profile";

export const metadata: Metadata = { title: "About" };

export default function About() {
  return (
    <article className="panel">
      <h1>About</h1>
      <p className="lead">
        I&apos;m {profile.name}, a B.Tech student in Computer Science and AI at Rishihood University, based in{" "}
        {profile.base}. I&apos;m CMO at East Vest, a start-up, and a Research Consultant at WorldQuant. I build and
        design websites, and I take on freelance work.
      </p>
      <p>{profile.goals}</p>
      <h2>Education</h2>
      <ol className="rows">
        {education.map((e) => (
          <li key={e.id} id={e.id} data-focus={e.id} data-guide={e.guide}>
            <h3>{e.school}</h3>
            <p>{e.detail}</p>
            <span className="when">{e.when}</span>
          </li>
        ))}
      </ol>
      <Next from="/about" />
    </article>
  );
}

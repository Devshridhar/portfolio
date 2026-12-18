import Room from "@/components/Room";
import Title from "@/components/Title";
import type { Metadata } from "next";
import { skills } from "@/content/profile";

export const metadata: Metadata = { title: "Skills" };

export default function Skills() {
  return (
    <Room>
      <section className="room first">
        <Title as="h1">Skills</Title>
        <p className="lead" data-a="rise">Only what I&apos;m happy to be asked about in an interview. More cases open as I learn.</p>
      </section>
      <section className="room">
        <div className="skills">
          {skills.map((s) => (
            <article key={s.id} className="skill" data-a="case" tabIndex={0} data-guide={s.guide}>
              <h2>{s.name}</h2>
              <p>{s.note}</p>
            </article>
          ))}
        </div>
      </section>
    </Room>
  );
}

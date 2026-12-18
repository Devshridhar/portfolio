import Room from "@/components/Room";
import Title from "@/components/Title";
import type { Metadata } from "next";
import { education, profile } from "@/content/profile";

export const metadata: Metadata = { title: "About" };

export default function About() {
  return (
    <Room>
      <section className="room first">
        <Title as="h1">About</Title>
        <p className="lead" data-a="rise">
          I&apos;m {profile.name}, a B.Tech student in Computer Science and AI at Rishihood University, based in{" "}
          {profile.base}. I&apos;m CMO at East Vest, a start-up, and a Research Consultant at WorldQuant. I build and
          design websites, and I take on freelance work.
        </p>
        <p className="lead dim" data-a="rise">{profile.goals}</p>
      </section>

      <section className="room">
        <Title as="h2">Education</Title>
        <div className="timeline">
          <span className="spine" data-a="draw" aria-hidden="true" />
          <ol>
          {education.map((e) => (
            <li key={e.id} className="stop" data-a="rise" data-guide={e.guide}>
              <span className="stop-when">{e.when}</span>
              <h3>{e.school}</h3>
              <p>{e.detail}</p>
            </li>
          ))}
          </ol>
        </div>
      </section>
    </Room>
  );
}

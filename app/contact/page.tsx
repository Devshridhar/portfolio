import Room from "@/components/Room";
import Title from "@/components/Title";
import type { Metadata } from "next";
import { profile } from "@/content/profile";
import CopyEmail from "@/components/CopyEmail";

export const metadata: Metadata = { title: "Contact" };

export default function Contact() {
  return (
    <Room>
    <section className="room first contact">
      <Title as="h1">Contact</Title>
      <p className="lead" data-a="rise">{profile.goals} The quickest way to reach me is email.</p>
      <div data-a="rise">
        <a className="big-link" href={`mailto:${profile.email}`} data-guide="Email goes straight to Devshri.">
          {profile.email}
        </a>
        <CopyEmail email={profile.email} />
      </div>
      {profile.contactFormUrl && (
        <p data-a="rise">
          <a className="btn" href={profile.contactFormUrl} target="_blank" rel="noreferrer">
            Send a message through the form
          </a>
        </p>
      )}
      <ul className="profiles">
        {profile.links.map((l) => (
          <li key={l.href} data-a="rise">
            <a href={l.href} target="_blank" rel="noreferrer" data-guide={`Devshri on ${l.label}.`}>
              <span>{l.label}</span>
              <span className="profiles-url">{l.href.replace(/^https:\/\/(www\.)?/, "")}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
    </Room>
  );
}

import type { Metadata } from "next";
import CopyEmail from "@/components/CopyEmail";
import Next from "@/components/Next";
import { profile } from "@/content/profile";

export const metadata: Metadata = { title: "Contact" };

export default function Contact() {
  return (
    <article className="panel">
      <h1>Contact</h1>
      <p className="lead">{profile.goals} The quickest way to reach me is email.</p>
      <div id="email" data-focus="email" data-guide="Email goes straight to Devshri.">
        <a className="big-link" href={`mailto:${profile.email}`}>{profile.email}</a>
        <CopyEmail email={profile.email} />
      </div>
      {profile.contactFormUrl && <p><a className="btn solid" href={profile.contactFormUrl} target="_blank" rel="noreferrer">Send a message through the form</a></p>}
      <h2>Profiles</h2>
      <ul className="profiles" id="links" data-focus="links">
        {profile.links.map((l) => <li key={l.href}><a href={l.href} target="_blank" rel="noreferrer"><span>{l.label}</span><span>Open profile</span></a></li>)}
      </ul>
      <Next from="/contact" />
    </article>
  );
}

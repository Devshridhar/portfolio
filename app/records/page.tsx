import Room from "@/components/Room";
import Title from "@/components/Title";
import type { Metadata } from "next";
import Exhibit from "@/components/Exhibit";
import { records } from "@/content/profile";

export const metadata: Metadata = { title: "Awards" };

export default function Records() {
  const total = records.reduce((n, w) => n + w.items.length, 0);
  return (
    <Room>
      <section className="room first">
        <Title as="h1">Awards</Title>
        <p className="lead" data-a="rise">
          {total} pieces, from the WorldQuant Challenge back to school. Click any case to see the certificate.
        </p>
        <nav className="wings" aria-label="Wings" data-a="rise">
          {records.map((w) => (
            <a key={w.id} href={`#${w.id}`}>{w.title}</a>
          ))}
        </nav>
      </section>
      {records.map((w) => (
        <section key={w.id} id={w.id} className="room wing">
          <Title as="h2">{w.title}</Title>
          <p className="room-intro" data-a="rise">{w.intro}</p>
          <div className={w.compact ? "cases compact" : "cases"}>
            {w.items.map((i) => (
              <Exhibit key={i.id} item={i} big={i.featured} />
            ))}
          </div>
        </section>
      ))}
    </Room>
  );
}

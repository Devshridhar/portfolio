import type { Metadata } from "next";
import Exhibit from "@/components/Exhibit";
import Next from "@/components/Next";
import { records, type Exhibit as Item } from "@/content/profile";

export const metadata: Metadata = { title: "Awards" };

// The strongest piece leads each category; a card left alone on the last row lies down to fill it.
const order = (items: Item[]) => [...items.filter((i) => i.featured), ...items.filter((i) => !i.featured)];
const lonely = (items: Item[]) => { const small = items.filter((i) => !i.featured); return small.length % 2 ? small.at(-1) : undefined; };

export default function Records() {
  const total = records.reduce((n, w) => n + w.items.length, 0);
  return (
    <article className="panel">
      <h1>Awards</h1>
      <p className="lead">{total} pieces, from the WorldQuant Challenge back to school. Click a card to see the certificate.</p>
      <nav className="wings" aria-label="Categories">
        {records.map((w) => <a key={w.id} href={`#${w.id}`}>{w.title}</a>)}
      </nav>
      {records.map((w) => (
        <section key={w.id} id={w.id} className="wing">
          <h2>{w.title}</h2>
          <p>{w.intro}</p>
          <div className={w.compact ? "cases compact" : "cases"}>
            {order(w.items).map((i) => <Exhibit key={i.id} item={i} big={i.featured} row={!w.compact && i === lonely(w.items)} />)}
          </div>
        </section>
      ))}
      <Next from="/records" />
    </article>
  );
}

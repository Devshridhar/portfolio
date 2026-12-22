import Link from "next/link";
import { rooms } from "@/content/profile";

/** The lift down to the next floor, at the end of every room. */
export default function Next({ from }: { from: string }) {
  const r = rooms[rooms.findIndex((x) => x.href === from) + 1];
  return r ? (
    <Link className="next" href={r.href}><span>Next floor down</span><strong>{r.title}</strong><span>{r.line}</span></Link>
  ) : (
    <Link className="next" href="/"><span>Back up</span><strong>Roof</strong><span>Take the lift to the top.</span></Link>
  );
}

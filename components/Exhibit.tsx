"use client";
import { useRef } from "react";
import Image from "next/image";
import type { Exhibit as E } from "@/content/profile";

function Medal({ tier }: { tier: string }) {
  return (
    <div className={`medal ${tier}`} aria-hidden="true">
      <span />
    </div>
  );
}

// A glass case: tilts toward the pointer, opens into a full view on click.
export default function Exhibit({ item, big = false }: { item: E; big?: boolean }) {
  const card = useRef<HTMLButtonElement>(null);
  const dlg = useRef<HTMLDialogElement>(null);

  const tilt = (e: React.PointerEvent) => {
    const r = card.current!.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
    card.current!.style.setProperty("--rx", `${-y * 10}deg`);
    card.current!.style.setProperty("--ry", `${x * 12}deg`);
    card.current!.style.setProperty("--gx", `${(x + 0.5) * 100}%`);
    card.current!.style.setProperty("--gy", `${(y + 0.5) * 100}%`);
  };
  const rest = () => {
    card.current!.style.setProperty("--rx", "0deg");
    card.current!.style.setProperty("--ry", "0deg");
  };

  return (
    <div className={`case-wrap${big ? " big" : ""}`} data-a="case-in">
      <button
        ref={card}
        className={`case${big ? " big" : ""}`}
        aria-label={`${item.title}${item.issuer ? `, ${item.issuer}` : ""}. Open certificate`}
        data-a="case"
        data-guide={item.guide}
        onPointerMove={tilt}
        onPointerLeave={rest}
        onClick={() => dlg.current?.showModal()}
      >
        <div className="case-pic">
          {item.image ? (
            <Image src={item.image} alt="" fill sizes={big ? "(max-width: 800px) 90vw, 50vw" : "(max-width: 800px) 90vw, 30vw"} />
          ) : (
            <Medal tier={item.medal ?? "gold"} />
          )}
        </div>
        <div className="plaque">
          {item.medal && <span className={`tier ${item.medal}`}>{item.medal}</span>}
          <h3>{item.title}</h3>
          {(item.issuer || item.year) && <p>{[item.issuer, item.year].filter(Boolean).join(", ")}</p>}
        </div>
        <span className="glare" aria-hidden="true" />
      </button>

      <dialog ref={dlg} className="viewer" data-lenis-prevent onClick={(e) => e.target === dlg.current && dlg.current?.close()}>
        <div className="viewer-in">
          <div className="viewer-pic">
            {item.image ? (
              <Image src={item.image} alt={`${item.title} certificate`} fill sizes="90vw" />
            ) : (
              <Medal tier={item.medal ?? "gold"} />
            )}
          </div>
          <div className="viewer-text">
            <h2>{item.title}</h2>
            {(item.issuer || item.year) && <p className="viewer-meta">{[item.issuer, item.year].filter(Boolean).join(", ")}</p>}
            <p>{item.description}</p>
            {item.link && <a className="inline-link" href={item.link.href} target="_blank" rel="noreferrer">{item.link.label}</a>}
            <button onClick={() => dlg.current?.close()}>Close</button>
          </div>
        </div>
      </dialog>
    </div>
  );
}

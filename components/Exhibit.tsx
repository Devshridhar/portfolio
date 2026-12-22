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

// A collectible card: tilts toward the pointer, opens the certificate on click.
export default function Exhibit({ item, big = false, row = false }: { item: E; big?: boolean; row?: boolean }) {
  const card = useRef<HTMLButtonElement>(null);
  const dlg = useRef<HTMLDialogElement>(null);

  const tilt = (e: React.PointerEvent) => {
    if (e.pointerType !== "mouse") return;
    const r = card.current!.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
    card.current!.style.setProperty("--rx", `${-y * 7}deg`);
    card.current!.style.setProperty("--ry", `${x * 8}deg`);
    card.current!.style.setProperty("--gx", `${(x + 0.5) * 100}%`);
  };
  const rest = () => { card.current!.style.setProperty("--rx", "0deg"); card.current!.style.setProperty("--ry", "0deg"); };
  const meta = [item.issuer, item.year].filter(Boolean).join(", ");

  return (
    <div id={item.id} className={`case-wrap${big ? " big" : row ? " row" : ""}`} data-focus={item.id} data-guide={item.guide}>
      <button ref={card} className={`case ${item.medal ?? ""}`} aria-label={`${item.title}${item.issuer ? `, ${item.issuer}` : ""}. Open certificate`} onPointerMove={tilt} onPointerLeave={rest} onClick={() => dlg.current?.showModal()}>
        <div className="case-pic">
          {item.image ? <Image src={item.image} alt="" fill sizes={big ? "(max-width: 800px) 92vw, 46vw" : "(max-width: 800px) 46vw, 24vw"} /> : <Medal tier={item.medal ?? "gold"} />}
        </div>
        <div className="plaque">
          <h3>{item.title}</h3>
          {meta && <p>{meta}</p>}
        </div>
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
            {meta && <p className="viewer-meta">{meta}</p>}
            <p>{item.description}</p>
            {item.link && <a className="inline-link" href={item.link.href} target="_blank" rel="noreferrer">{item.link.label}</a>}
            <button className="btn ghost small" onClick={() => dlg.current?.close()}>Close</button>
          </div>
        </div>
      </dialog>
    </div>
  );
}

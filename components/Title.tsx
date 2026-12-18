// A room title whose letters can tumble in (see motion.ts). Letters are grouped
// per word so lines only break between words.
export default function Title({ as: Tag = "h2", children, className = "" }: { as?: "h1" | "h2"; children: string; className?: string }) {
  const words = children.split(" ");
  return (
    <Tag className={`${Tag === "h1" ? "room-title" : "section-title"} ${className}`} data-a="title" aria-label={children}>
      {words.map((w, i) => (
        <span key={i} aria-hidden="true">
          <span className="word">
            {[...w].map((ch, j) => (
              <span key={j} className="ch">{ch}</span>
            ))}
          </span>
          {i < words.length - 1 ? " " : ""}
        </span>
      ))}
    </Tag>
  );
}

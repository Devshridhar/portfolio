"use client";
import { useEffect, useRef } from "react";
import { animateRoom } from "./motion";

// Wraps a page; wires its scroll animations once React has hydrated it.
export default function Room({ children }: { children: React.ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => animateRoom(ref.current!), []);
  return <div ref={ref}>{children}</div>;
}

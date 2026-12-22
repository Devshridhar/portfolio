import type { Metadata, Viewport } from "next";
import { Hanken_Grotesk, Rajdhani } from "next/font/google";
import Shell from "@/components/Shell";
import { profile } from "@/content/profile";
import "./globals.css";

// Rajdhani: drawn in India, in Latin and Devanagari, so the city's signs can use both.
const display = Rajdhani({ weight: ["500", "600", "700"], subsets: ["latin", "devanagari"], variable: "--f-display" });
const body = Hanken_Grotesk({ subsets: ["latin"], variable: "--f-body" });

export const metadata: Metadata = {
  title: { default: `${profile.name}: portfolio`, template: `%s, ${profile.name}` },
  description: `${profile.name}: ${profile.roles.join(", ")}. A 3D museum of work, records and certificates.`,
};
export const viewport: Viewport = { themeColor: "#0a141b" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable}`} suppressHydrationWarning>
      <body>
        {/* Before first paint: on the front page, hold the page's parts back so the bots can carry them in. */}
        <script dangerouslySetInnerHTML={{ __html: `if(location.pathname==="/"&&!matchMedia("(prefers-reduced-motion: reduce)").matches){const d=document.documentElement.dataset;d.intro="on";setTimeout(()=>{if(!d.world)delete d.intro},6000)}` }} />
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}

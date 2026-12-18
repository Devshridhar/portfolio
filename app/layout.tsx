import type { Metadata } from "next";
import { Michroma, Hanken_Grotesk } from "next/font/google";
import Shell from "@/components/Shell";
import { profile } from "@/content/profile";
import "./globals.css";

const display = Michroma({ weight: "400", subsets: ["latin"], variable: "--f-display" });
const body = Hanken_Grotesk({ subsets: ["latin"], variable: "--f-body" });

export const metadata: Metadata = {
  title: { default: `${profile.name}: portfolio`, template: `%s · ${profile.name}` },
  description: `${profile.name}: ${profile.roles.join(", ")}. A museum of work, records and certificates.`,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable}`} suppressHydrationWarning>
      <head>
        {/* Skip the intro before first paint for returning visitors and reduced-motion users. */}
        <script
          dangerouslySetInnerHTML={{
            __html: `try{if(sessionStorage.getItem("intro")==="1"||matchMedia("(prefers-reduced-motion: reduce)").matches)document.documentElement.classList.add("seen")}catch(e){}`,
          }}
        />
      </head>
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}

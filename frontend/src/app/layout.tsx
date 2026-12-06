import type { Metadata } from "next";
import { Plus_Jakarta_Sans, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { C2Provider } from "@/context/C2Context";

const jakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-jakarta",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-jetbrains-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Indian Army Procurement & C2 Console",
  description: "DPM 2025 Multi-Agent Procurement & Command Governance Platform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`dark ${jakarta.variable} ${jetbrainsMono.variable}`}>
      <body className="font-sans bg-obsidian text-slate-100 text-sm leading-relaxed antialiased">
        <div className="relative z-10 min-h-screen">
          <C2Provider>{children}</C2Provider>
        </div>
      </body>
    </html>
  );
}

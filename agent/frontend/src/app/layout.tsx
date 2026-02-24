import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OpenTriage — Clinical Decision Support",
  description: "AI-assisted clinical triage for healthcare providers",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-slate-400 text-slate-900 antialiased">{children}</body>
    </html>
  );
}

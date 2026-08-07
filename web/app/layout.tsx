import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Casa Altinho — Digital Twin",
  description:
    "Interactive digital twin of Casa Altinho, Nerul, North Goa. 19 villas across five terraces, derived from the architect's CAD.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="h-full antialiased">{children}</body>
    </html>
  );
}

import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const sans = Inter({
  subsets: ["latin"],
  variable: "--font-sans-file",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Sheaf readout · Table-2 headline falsified (scoped)",
  description:
    "Reproduction of Grant and Wang, arXiv 2610.17117. Verdict: falsified (scoped strictly to the Table-2 headline comparison) — official-code bug (identity-map LEACE) + weak baseline. Working LEACE and label-free top-1-PC removal remove ~38–61% of the H⁰ − B0 gap across all 8 Table 2 models.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={sans.variable}>
      <body>{children}</body>
    </html>
  );
}

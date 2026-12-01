import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const sans = Inter({
  subsets: ["latin"],
  variable: "--font-sans-file",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Sheaf readout · the full state wins",
  description:
    "Reproduction of Grant and Wang, arXiv 2610.17117. v1 is inconclusive. v2 is falsified: full-state ZCA beats sheaf H⁰, and the paper’s LEACE eraser is the identity.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={sans.variable}>
      <body>{children}</body>
    </html>
  );
}

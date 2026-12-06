import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const sans = Inter({
  subsets: ["latin"],
  variable: "--font-sans-file",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Sheaf readout · the headline reproduces against a vacuous LEACE baseline",
  description:
    "Reproduction of Grant and Wang, arXiv 2610.17117. The headline numbers reproduce. The official LEACE baseline is the identity, so the comparison is against a vacuous baseline. Full ZCA is a separate stronger baseline, not an explanation of that gap.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={sans.variable}>
      <body>{children}</body>
    </html>
  );
}

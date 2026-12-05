import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const sans = Inter({
  subsets: ["latin"],
  variable: "--font-sans-file",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Sheaf readout · headline reproduces, attribution does not",
  description:
    "Reproduction of Grant and Wang, arXiv 2610.17117. The +17.1 pp headline reproduces at 16.48 pp. The official LEACE baseline is a no-op, and full ZCA beats the sheaf.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={sans.variable}>
      <body>{children}</body>
    </html>
  );
}

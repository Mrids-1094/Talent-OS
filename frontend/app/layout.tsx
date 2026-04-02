import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Talent OS",
  description: "Super-agent HCM portal for Recruiters, Managers, and Employees",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}

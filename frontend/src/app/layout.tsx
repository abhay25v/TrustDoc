import type { Metadata } from "next";
import { Sidebar } from "@/components/Sidebar";
import "./globals.css";

export const metadata: Metadata = {
  title: "TrustDoc AI — Zero Silent Errors",
  description:
    "Document intelligence reliability and verification engine for BharatGen Patram 1.5.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="light">
      <body className="bg-white text-gray-900 antialiased">
        <div className="flex min-h-screen">
          <Sidebar />
          <main className="flex-1 min-w-0 bg-white">
            <div className="max-w-7xl mx-auto px-6 py-8 lg:px-8">{children}</div>
          </main>
        </div>
      </body>
    </html>
  );
}

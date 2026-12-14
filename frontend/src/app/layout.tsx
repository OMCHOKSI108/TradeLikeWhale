
import type { Metadata } from "next";

import "./globals.css";
import { Providers } from "@/components/providers";



export const metadata: Metadata = {
  title: "TradeLikeWhale",
  description: "Professional trading dashboard",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={`bg-[var(--background)] text-[var(--foreground)]`}>

        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  );
}

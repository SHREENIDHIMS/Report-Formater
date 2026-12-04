import type { Metadata } from "next";
import { Geist_Mono, Google_Sans_Flex } from "next/font/google";
import { FeedbackProvider } from "@/components/feedback/FeedbackProvider.tsx";
import "./globals.css";

const googleSans = Google_Sans_Flex({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "VTU Report Studio — Format your project report",
  description: "Create, format, validate and export your VTU engineering project report.",
};

// Sets the theme and drawer state before first paint. Storage can throw in private mode.
const themeScript = `try{var t=localStorage.getItem("reportstudio-theme");if(!t)t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=t;document.documentElement.dataset.rail=localStorage.getItem("reportstudio-rail")==="closed"?"closed":"open"}catch(e){}`;

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en-IN" className={`${googleSans.variable} ${geistMono.variable} h-full antialiased`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="min-h-full">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-surface focus:p-3 focus:text-text">
          Skip to content
        </a>
        <FeedbackProvider>{children}</FeedbackProvider>
      </body>
    </html>
  );
}

import type { Metadata } from "next";
import { Geist_Mono, Google_Sans_Flex } from "next/font/google";
import { Suspense } from "react";
import { PrimaryNav } from "@/components/PrimaryNav";
import { FeedbackProvider } from "@/components/feedback/FeedbackProvider";
import "./globals.css";

const googleSans = Google_Sans_Flex({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "TaskTrack",
  description: "Intern task, assessment and review platform",
};

const themeScript = `try{var t=localStorage.getItem("interntrack-theme");if(!t)t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=t;document.documentElement.dataset.rail=localStorage.getItem("interntrack-rail")==="closed"?"closed":"open"}catch(e){}`;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en-GB"
      className={`${googleSans.variable} ${geistMono.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <head><script dangerouslySetInnerHTML={{ __html: themeScript }} /></head>
      <body className="min-h-full">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:p-2 focus:bg-surface focus:text-text"
        >
          Skip to content
        </a>
        <FeedbackProvider>
        <div className="app-content min-h-screen">
          <Suspense fallback={<div className="h-12" aria-hidden="true" />}>
            <PrimaryNav />
          </Suspense>
        <main id="main" className="mx-auto w-full max-w-[100rem] px-4 pb-28 pt-7 sm:px-6 lg:pb-12 lg:pr-12 lg:pt-8">
          {children}
        </main>
        </div>
        </FeedbackProvider>
      </body>
    </html>
  );
}

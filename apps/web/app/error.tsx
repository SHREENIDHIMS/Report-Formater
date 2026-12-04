"use client";

import Link from "next/link";

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <main id="main" className="mx-auto w-full max-w-xl px-4 py-16">
      <div className="it-card flex flex-col items-start gap-5" role="alert">
        <h1 className="it-page-title">Something went wrong</h1>
        <p className="it-muted">This screen could not be shown.</p>
        <div className="flex flex-wrap gap-3">
          <button type="button" className="it-button it-button-primary" onClick={reset}>
            Try again
          </button>
          <Link className="it-button it-button-ghost" href="/dashboard">
            Go to your projects
          </Link>
        </div>
      </div>
    </main>
  );
}

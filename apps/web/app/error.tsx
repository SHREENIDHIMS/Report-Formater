"use client";

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="app shell">
      <div className="state state-error" role="alert">
        <h1>Something went wrong</h1>
        <p>This screen could not be shown.</p>
        <div className="actions">
          <button type="button" className="btn" onClick={reset}>
            Try again
          </button>
        </div>
      </div>
    </main>
  );
}

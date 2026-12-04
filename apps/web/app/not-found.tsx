import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main" className="mx-auto w-full max-w-xl px-4 py-16">
      <div className="it-card flex flex-col items-start gap-5">
        <h1 className="it-page-title">Page not found</h1>
        <p className="it-muted">This address does not point to anything in Report Studio.</p>
        <Link className="it-button it-button-primary" href="/dashboard">
          Go to your projects
        </Link>
      </div>
    </main>
  );
}

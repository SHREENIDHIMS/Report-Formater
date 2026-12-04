import Link from "next/link";

export default function NotFound() {
  return (
    <main className="app shell">
      <h1>Page not found</h1>
      <p>This address does not point to anything in Report Studio.</p>
      <div className="actions">
        <Link className="btn btn-primary" href="/dashboard">
          Go to your projects
        </Link>
      </div>
    </main>
  );
}

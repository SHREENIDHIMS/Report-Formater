import Link from "next/link";

export default function AppLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <>
      <a className="skip-link" href="#content">
        Skip to content
      </a>
      <header className="topbar shell">
        <Link className="brand" href="/" aria-label="VTU Report Studio home">
          <span className="brand-mark">R</span>
          <span>
            report<span className="brand-light">studio</span>
          </span>
        </Link>
        <nav aria-label="Main navigation">
          <Link className="nav-cta" href="/dashboard">
            Dashboard
          </Link>
        </nav>
      </header>
      <main className="app shell" id="content" tabIndex={-1}>
        {children}
      </main>
      <footer className="footer shell">
        <p>Independent student tool. Template applicability must be checked against the selected scheme and college instructions.</p>
      </footer>
    </>
  );
}

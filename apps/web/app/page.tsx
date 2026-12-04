import Link from "next/link";
import { Brand } from "@/components/shell/brand.tsx";
import { ThemeToggle } from "@/components/shell/theme-toggle.tsx";

const modes = [
  {
    title: "Automatic",
    description: "Upload an existing Word report. Review detected sections and formatting changes before applying them.",
    tag: "I already have a DOCX",
    available: true,
  },
  {
    title: "Manual",
    description: "Start with a guided report outline. Add chapters, tables, figures and references in a structured editor.",
    tag: "Start from scratch",
    available: false,
  },
  {
    title: "Hybrid",
    description: "Import your report, apply safe formatting fixes, then edit and complete it in the browser.",
    tag: "Format + continue editing",
    available: true,
  },
];

const steps = [
  ["Choose a format", "Select an available VTU template version for your course and cohort."],
  ["Build or upload", "Start manually, import DOCX, or combine both workflows."],
  ["Review and export", "Inspect formatting findings and export DOCX plus PDF."],
];

const benefits = [
  ["Format-aware", "Work against a selected, versioned VTU template—not a generic Word theme."],
  ["Editable output", "Keep an editable DOCX and a rendered PDF for printing or submission."],
  ["Visible checks", "See what passed, what needs review and which rule each finding came from."],
];

function Section({ id, kicker, title, children }: { id: string; kicker: string; title: string; children: React.ReactNode }) {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="space-y-4">
      <div className="space-y-1">
        <p className="it-kicker">{kicker}</p>
        <h2 id={`${id}-title`} className="it-section-title">{title}</h2>
      </div>
      {children}
    </section>
  );
}

export default function Home() {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 sm:px-6">
      <header className="flex flex-wrap items-center gap-3 py-5">
        <Brand />
        <nav aria-label="Main navigation" className="ml-auto flex items-center gap-2">
          <a className="it-button it-button-ghost !hidden md:!inline-flex" href="#modes">Workflows</a>
          <a className="it-button it-button-ghost !hidden md:!inline-flex" href="#how-it-works">How it works</a>
          <ThemeToggle />
          <Link className="it-button it-button-secondary" href="/dashboard">Get started</Link>
        </nav>
      </header>

      <main id="main" className="space-y-12 pb-12 pt-6">
        <div className="grid items-center gap-8 lg:grid-cols-2">
          <div className="space-y-5">
            <p className="it-kicker">Built for VTU project reports</p>
            <h1 className="it-page-title">Your project. Your format. Less time fixing Word.</h1>
            <p className="it-muted max-w-xl">
              Create a report from scratch or bring the one you already wrote. Apply a selected VTU format, review the
              changes and export an editable Word document plus PDF.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link className="it-button it-button-primary" href="/dashboard">Start your report</Link>
              <a className="it-button it-button-ghost" href="#how-it-works">See how it works</a>
            </div>
            <p className="it-card-soft text-sm text-muted">
              Available today: projects and DOCX upload. Manual mode, formatting, editing, validation and export are
              not available yet.
            </p>
          </div>

          <figure className="it-card mx-auto w-full max-w-sm space-y-5 text-center">
            <p className="it-kicker">Visvesvaraya Technological University</p>
            <div className="space-y-2 border-y border-border py-8">
              <p className="text-xs text-muted">A PROJECT REPORT ON</p>
              <p className="text-2xl font-semibold tracking-tight">Smart Campus Management System</p>
              <p className="text-xs text-muted">Submitted in partial fulfilment of the requirements</p>
            </div>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <p><span className="block text-muted">Submitted by</span>Student Name</p>
              <p><span className="block text-muted">Under the guidance of</span>Guide Name</p>
            </div>
            <figcaption className="text-xs text-muted">Illustrative cover page, not a verified VTU template.</figcaption>
          </figure>
        </div>

        <Section id="modes" kicker="Three ways to get started" title="Start wherever your report is">
          <ul className="grid gap-4 md:grid-cols-3">
            {modes.map((mode) => (
              <li className="it-card flex flex-col items-start gap-3" key={mode.title}>
                <span className="it-badge it-badge-neutral">{mode.tag}</span>
                <h3 className="text-lg font-semibold">{mode.title}</h3>
                <p className="it-muted flex-1 text-sm">{mode.description}</p>
                {mode.available ? (
                  <Link className="it-button it-button-secondary" href="/dashboard" aria-label={`Start with ${mode.title} mode`}>
                    Start with a project
                  </Link>
                ) : (
                  <span className="it-badge it-badge-warn"><span aria-hidden="true">○</span>Not yet available</span>
                )}
              </li>
            ))}
          </ul>
        </Section>

        <Section id="how-it-works" kicker="A clearer way to finish" title="From working draft to submission-ready">
          <ol className="it-card divide-y divide-border !py-2">
            {steps.map(([title, text], index) => (
              <li className="flex gap-4 py-4" key={title}>
                <span aria-hidden="true" className="grid size-8 shrink-0 place-items-center rounded-full bg-tint text-sm font-semibold text-on-tint">{index + 1}</span>
                <div>
                  <p className="font-semibold">{title}</p>
                  <p className="it-muted text-sm">{text}</p>
                </div>
              </li>
            ))}
          </ol>
        </Section>

        <Section id="trust" kicker="Made for the details" title="Formatting should be the easy part">
          <ul className="grid gap-4 md:grid-cols-3">
            {benefits.map(([title, text]) => (
              <li className="it-card space-y-2" key={title}>
                <h3 className="font-semibold">{title}</h3>
                <p className="it-muted text-sm">{text}</p>
              </li>
            ))}
          </ul>
        </Section>
      </main>

      <footer className="space-y-1 border-t border-border py-8 text-xs text-muted">
        <p>Independent student tool. Template applicability must be checked against the selected scheme and college instructions.</p>
        <p>© {new Date().getFullYear()} VTU Report Studio · Working name</p>
      </footer>
    </div>
  );
}

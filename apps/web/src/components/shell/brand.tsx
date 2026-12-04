import Link from "next/link";

export function Brand({ className = "" }: { className?: string }) {
  return (
    <Link href="/" className={`flex min-h-11 items-center gap-3 font-semibold text-text ${className}`} aria-label="VTU Report Studio home">
      <span aria-hidden="true" className="grid size-10 shrink-0 place-items-center rounded-control bg-primary text-xs font-bold text-primary-contrast">
        RS
      </span>
      <span>Report Studio</span>
    </Link>
  );
}

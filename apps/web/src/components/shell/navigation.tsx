"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useSyncExternalStore } from "react";
import { Brand } from "./brand.tsx";
import { Icon, type IconName } from "./icon.tsx";
import { ThemeToggle } from "./theme-toggle.tsx";

// Only screens that exist are listed. Add an entry here when a new section ships.
const ITEMS: readonly { href: string; label: string; icon: IconName }[] = [
  { href: "/", label: "Home", icon: "home" },
  { href: "/dashboard", label: "Projects", icon: "projects" },
];

const railEvent = "reportstudio-rail";

function subscribeRail(callback: () => void) {
  window.addEventListener(railEvent, callback);
  window.addEventListener("storage", callback);
  return () => {
    window.removeEventListener(railEvent, callback);
    window.removeEventListener("storage", callback);
  };
}

const readRail = () => document.documentElement.dataset.rail !== "closed";

export function Navigation() {
  const pathname = usePathname();
  const railOpen = useSyncExternalStore(subscribeRail, readRail, () => true);
  // Project, report and job screens all belong to the Projects section.
  const active = (href: string) => (href === "/" ? pathname === "/" : true);

  function changeRail() {
    const next = !railOpen;
    document.documentElement.dataset.rail = next ? "open" : "closed";
    try {
      localStorage.setItem("reportstudio-rail", next ? "open" : "closed");
    } catch {
      /* storage may be disabled */
    }
    window.dispatchEvent(new Event(railEvent));
  }

  return (
    <>
      <div className={`desktop-rail fixed inset-y-0 left-0 z-30 hidden flex-col border-r border-border bg-surface lg:flex ${railOpen ? "w-[256px]" : "w-[72px]"}`}>
        <Link href="/" className="flex h-16 shrink-0 items-center gap-3 border-b border-border px-4 text-text" aria-label="VTU Report Studio home">
          <span aria-hidden="true" className="grid size-10 shrink-0 place-items-center rounded-control bg-primary text-xs font-bold text-primary-contrast">
            RS
          </span>
          <span className={railOpen ? "truncate font-semibold" : "sr-only"}>Report Studio</span>
        </Link>
        <nav aria-label="Primary" className="flex-1 overflow-y-auto p-2">
          <ul className="space-y-1">
            {ITEMS.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  aria-current={active(item.href) ? "page" : undefined}
                  title={railOpen ? undefined : item.label}
                  className={`flex min-h-14 items-center gap-3 rounded-full px-4 text-sm font-semibold ${active(item.href) ? "bg-tint text-on-tint" : "text-text hover:bg-surface-2"}`}
                >
                  <Icon name={item.icon} className="size-5 shrink-0" />
                  <span className={railOpen ? "whitespace-nowrap" : "sr-only"}>{item.label}</span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <div className="shrink-0 border-t border-border p-2">
          <button
            type="button"
            onClick={changeRail}
            aria-expanded={railOpen}
            aria-label={railOpen ? "Collapse navigation" : "Expand navigation"}
            className="flex min-h-11 w-full items-center gap-3 rounded-full px-4 text-sm font-semibold text-muted hover:bg-surface-2"
          >
            <Icon name="chevron" className={`size-5 shrink-0 ${railOpen ? "rotate-180" : ""}`} />
            <span className={railOpen ? "" : "sr-only"}>{railOpen ? "Collapse" : "Expand"}</span>
          </button>
        </div>
      </div>

      <header className="relative z-20 mx-auto flex w-full max-w-[100rem] items-center gap-3 px-4 pb-2 pt-5 sm:px-6 lg:pr-12">
        <Brand className="lg:hidden" />
        <div className="ml-auto">
          <ThemeToggle />
        </div>
      </header>

      <nav aria-label="Primary mobile" className="fixed inset-x-3 bottom-3 z-30 rounded-card bg-surface p-1.5 shadow-popup lg:hidden">
        <ul className="grid grid-cols-2 gap-1">
          {ITEMS.map((item) => (
            <li key={item.href}>
              <Link
                href={item.href}
                aria-current={active(item.href) ? "page" : undefined}
                className={`flex min-h-14 flex-col items-center justify-center gap-1 rounded-[22px] px-1 text-[11px] font-semibold ${active(item.href) ? "bg-tint text-on-tint" : "text-muted hover:bg-surface-2"}`}
              >
                <Icon name={item.icon} className="size-5" />
                <span>{item.label}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </>
  );
}

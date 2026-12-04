"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useSyncExternalStore } from "react";
import { NAV_GROUPS, type NavItem } from "@/server/auth/nav";
import { SignOutButton } from "./SignOutButton";
import { Icon, type IconName } from "./ui/Icon";

const icons: Record<string, IconName> = {
  "/": "home", "/tasks": "tasks", "/projects": "projects", "/check-ins": "checkins", "/inbox": "queue","/assessments": "assessment", "/goals": "tasks", "/learning": "assessment", "/reviews": "reviews", "/reports": "reviews", "/review": "queue", "/admin": "admin",
};
const railEvent = "interntrack-rail";
function subscribeRail(callback: () => void) {
  window.addEventListener(railEvent, callback);
  window.addEventListener("storage", callback);
  return () => { window.removeEventListener(railEvent, callback); window.removeEventListener("storage", callback); };
}
function readRail() { return document.documentElement.dataset.rail !== "closed"; }

function NavIcon({ href, name, unread, className }: { href: string; name: IconName; unread: number; className: string }) {
  const badge = href === "/inbox" && unread > 0;
  return (
    <span className="relative inline-flex shrink-0">
      <Icon name={name} className={className} />
      {badge && (
        <span aria-hidden="true" className="absolute -right-1.5 -top-1.5 inline-flex min-w-[1.1rem] items-center justify-center rounded-full bg-danger-bg px-1 py-px text-[10px] font-bold leading-none text-danger">
          {unread > 99 ? "99+" : unread}
        </span>
      )}
    </span>
  );
}

function ThemeToggle() {
  function toggle() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("interntrack-theme", next); } catch { /* storage may be disabled */ }
  }
  return <button type="button" onClick={toggle} className="grid size-11 place-items-center rounded-full bg-surface text-text hover:bg-surface-2" aria-label="Toggle color theme"><Icon name="moon" className="size-5 dark:hidden" /><Icon name="sun" className="hidden size-5 dark:block" /></button>;
}

export function NavigationChrome({ items, userName, unread = 0 }: { items: NavItem[]; userName: string | null; unread?: number }) {
  const pathname = usePathname();
  const railOpen = useSyncExternalStore(subscribeRail, readRail, () => true);
  function changeRail() {
    const next = !railOpen;
    document.documentElement.dataset.rail = next ? "open" : "closed";
    try { localStorage.setItem("interntrack-rail", next ? "open" : "closed"); } catch { /* storage may be disabled */ }
    window.dispatchEvent(new Event(railEvent));
  }
  const active = (href: string) => href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
  const primaryMobile = items.filter((item) => ["/", "/tasks", "/assessments", "/reviews"].includes(item.href));
  const extra = items.filter((item) => !primaryMobile.includes(item));

  return <>
    {userName && (
      <div className={`desktop-rail fixed inset-y-0 left-0 z-30 hidden flex-col border-r border-border bg-surface lg:flex ${railOpen ? "w-[256px]" : "w-[72px]"}`}>
        <Link href="/" className="flex h-16 shrink-0 items-center gap-3 border-b border-border px-4 text-text" aria-label="TaskTrack home">
          <span className="grid size-10 shrink-0 place-items-center rounded-control bg-primary text-sm font-bold tracking-tight text-primary-contrast">IT</span>
          <span className={`truncate font-semibold ${railOpen ? "" : "sr-only"}`}>TaskTrack</span>
        </Link>
        <nav aria-label="Primary" className="flex-1 overflow-y-auto p-2">
          <div className="space-y-3">{NAV_GROUPS.filter((group) => items.some((item) => item.group === group)).map((group) => <div key={group} role="group" aria-label={group}><p className={`px-4 pb-1 text-xs font-semibold uppercase tracking-wide text-muted ${railOpen ? "" : "sr-only"}`}>{group}</p><ul className="space-y-1">{items.filter((item) => item.group === group).map((item) => <li key={item.href}><Link href={item.href} aria-current={active(item.href) ? "page" : undefined} title={railOpen ? undefined : item.label} className={`flex min-h-14 items-center gap-3 rounded-full px-4 text-sm font-semibold transition-colors ${active(item.href) ? "bg-tint text-on-tint" : "text-text hover:bg-surface-2"}`}><NavIcon href={item.href} name={icons[item.href] ?? "tasks"} unread={unread} className="size-5" /><span className={railOpen ? "whitespace-nowrap" : "sr-only"}>{item.label}{item.href === "/inbox" && unread > 0 ? ` (${unread} unread)` : ""}</span></Link></li>)}</ul></div>)}</div>
        </nav>
        <div className="shrink-0 border-t border-border p-2">
          <button type="button" onClick={changeRail} aria-expanded={railOpen} aria-label={railOpen ? "Collapse navigation" : "Expand navigation"} className="flex min-h-11 w-full items-center gap-3 rounded-full px-4 text-sm font-semibold text-muted hover:bg-surface-2"><Icon name="chevron" className={`size-5 ${railOpen ? "rotate-180" : ""}`} /><span className={railOpen ? "" : "sr-only"}>{railOpen ? "Collapse" : "Expand"}</span></button>
        </div>
      </div>
    )}

    <header className="relative z-20 mx-auto flex w-full max-w-[100rem] items-center gap-3 px-4 pb-2 pt-5 sm:px-6 lg:pr-12 lg:pt-10">
      <Link href="/" className="flex min-h-11 items-center gap-3 font-semibold text-text lg:hidden"><span className="grid size-10 place-items-center rounded-control bg-brand-lime text-xs font-bold text-brand-lime-contrast">IT</span><span>TaskTrack</span></Link>
      <div className="ml-auto flex items-center gap-2"><ThemeToggle />
        {userName ? <details className="relative"><summary className="flex min-h-11 cursor-pointer list-none items-center gap-2 rounded-full bg-surface px-3 text-sm font-semibold text-text hover:bg-surface-2" aria-label="Account menu"><span className="grid size-8 place-items-center rounded-full bg-ok-bg text-xs text-ok">{userName.split(/\s+/).map((part) => part[0]).slice(0, 2).join("").toUpperCase()}</span><span className="hidden max-w-32 truncate sm:block">{userName}</span><Icon name="chevron" className="size-4 rotate-90" /></summary><div className="absolute right-0 mt-2 w-56 rounded-card bg-surface p-3 shadow-popup"><p className="px-3 py-2 text-xs text-muted">Signed in as {userName}</p>{extra.map((item) => <Link key={item.href} href={item.href} className="flex min-h-11 items-center gap-2 rounded-control px-3 text-sm hover:bg-surface-2"><NavIcon href={item.href} name={icons[item.href] ?? "tasks"} unread={unread} className="size-4" />{item.label}{item.href === "/inbox" && unread > 0 ? ` (${unread} unread)` : ""}</Link>)}<Link href="/profile" className="flex min-h-11 items-center rounded-control px-3 text-sm hover:bg-surface-2">Profile and password</Link><SignOutButton /></div></details> : <Link href="/login" className="it-button it-button-primary">Sign in</Link>}
      </div>
    </header>

    {userName && <nav aria-label="Primary mobile" className="fixed inset-x-3 bottom-3 z-30 rounded-card bg-surface p-1.5 shadow-popup lg:hidden"><ul className="grid grid-cols-4 gap-1">{primaryMobile.map((item) => <li key={item.href}><Link href={item.href} aria-current={active(item.href) ? "page" : undefined} className={`flex min-h-14 flex-col items-center justify-center gap-1 rounded-[22px] px-1 text-[11px] font-semibold ${active(item.href) ? "bg-tint text-on-tint" : "text-muted hover:bg-surface-2"}`}><NavIcon href={item.href} name={icons[item.href] ?? "tasks"} unread={unread} className="size-5" /><span>{item.label}{item.href === "/inbox" && unread > 0 ? ` (${unread} unread)` : ""}</span></Link></li>)}</ul></nav>}
  </>;
}

"use client";

import { Icon } from "./icon.tsx";

export function ThemeToggle() {
  function toggle() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("reportstudio-theme", next);
    } catch {
      /* storage may be disabled */
    }
  }
  return (
    <button type="button" onClick={toggle} className="grid size-11 place-items-center rounded-full bg-surface text-text hover:bg-surface-2" aria-label="Toggle color theme">
      <Icon name="moon" className="size-5 dark:hidden" />
      <Icon name="sun" className="hidden size-5 dark:block" />
    </button>
  );
}

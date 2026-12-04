import { Navigation } from "@/components/shell/navigation.tsx";

export default function AppLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="app-content flex min-h-screen flex-col">
      <Navigation />
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-[100rem] flex-1 px-4 pt-4 focus:outline-none sm:px-6 lg:pr-12">
        <div className="max-w-4xl space-y-8">{children}</div>
      </main>
      <footer className="mx-auto w-full max-w-[100rem] px-4 pb-28 pt-10 text-xs text-muted sm:px-6 lg:pb-8 lg:pr-12">
        Independent student tool. Template applicability must be checked against the selected scheme and college instructions.
      </footer>
    </div>
  );
}

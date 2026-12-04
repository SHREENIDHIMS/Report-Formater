import type { Metadata } from "next";
import { Dashboard } from "@/components/dashboard.tsx";

export const metadata: Metadata = { title: "Projects — VTU Report Studio" };

export default function DashboardPage() {
  return <Dashboard />;
}

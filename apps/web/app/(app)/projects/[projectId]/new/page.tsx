import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { NewReport } from "@/components/new-report.tsx";
import { isUuid } from "@/lib/format.ts";

export const metadata: Metadata = { title: "New report — VTU Report Studio" };

export default async function NewReportPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = await params;
  if (!isUuid(projectId)) notFound();
  return <NewReport key={projectId} projectId={projectId} />;
}

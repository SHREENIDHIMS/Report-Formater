import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ReportView } from "@/components/report-view.tsx";
import { isUuid } from "@/lib/format.ts";

export const metadata: Metadata = { title: "Report — VTU Report Studio" };

export default async function ReportPage({
  params,
  searchParams,
}: {
  params: Promise<{ documentId: string }>;
  searchParams: Promise<{ job?: string | string[] }>;
}) {
  const { documentId } = await params;
  const { job } = await searchParams;
  if (!isUuid(documentId)) notFound();
  const jobId = typeof job === "string" && isUuid(job) ? job : null;
  return <ReportView key={documentId} documentId={documentId} jobId={jobId} />;
}

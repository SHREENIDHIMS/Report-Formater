import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { JobStatusPanel } from "@/components/job-status.tsx";
import { Breadcrumbs, PageHeader } from "@/components/ui.tsx";
import { isUuid } from "@/lib/format.ts";

export const metadata: Metadata = { title: "Job status — VTU Report Studio" };

export default async function JobPage({ params }: { params: Promise<{ jobId: string }> }) {
  const { jobId } = await params;
  if (!isUuid(jobId)) notFound();
  return (
    <>
      <Breadcrumbs items={[{ href: "/dashboard", label: "Projects" }]} />
      <PageHeader kicker="Import" title="Job status" />
      <JobStatusPanel key={jobId} jobId={jobId} showReportLink />
    </>
  );
}

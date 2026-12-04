import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { JobStatusPanel } from "@/components/job-status.tsx";
import { isUuid } from "@/lib/format.ts";

export const metadata: Metadata = { title: "Job status — VTU Report Studio" };

export default async function JobPage({ params }: { params: Promise<{ jobId: string }> }) {
  const { jobId } = await params;
  if (!isUuid(jobId)) notFound();
  return (
    <>
      <nav className="crumbs" aria-label="Breadcrumb">
        <Link href="/dashboard">Projects</Link>
      </nav>
      <div className="page-head">
        <h1>Job status</h1>
      </div>
      <JobStatusPanel key={jobId} jobId={jobId} showReportLink />
    </>
  );
}

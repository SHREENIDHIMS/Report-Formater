import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ProjectView } from "@/components/project-view.tsx";
import { isUuid } from "@/lib/format.ts";

export const metadata: Metadata = { title: "Project — VTU Report Studio" };

export default async function ProjectPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = await params;
  if (!isUuid(projectId)) notFound();
  return <ProjectView key={projectId} projectId={projectId} />;
}

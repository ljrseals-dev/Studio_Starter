import { createFileRoute } from "@tanstack/react-router";
import { ProjectDetail } from "@/components/studio/project-detail";
import { Shell } from "@/components/studio/shell";

export const Route = createFileRoute("/project/$projectId")({
  component: function ProjectPage() {
    const { projectId } = Route.useParams();
    return (
      <Shell>
        <ProjectDetail projectId={projectId} />
      </Shell>
    );
  },
});

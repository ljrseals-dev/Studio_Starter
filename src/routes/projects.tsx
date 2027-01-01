import { createFileRoute } from "@tanstack/react-router";
import { Projects } from "@/components/studio/projects";
import { Shell } from "@/components/studio/shell";

export const Route = createFileRoute("/projects")({
  component: function ProjectsPage() {
    return (
      <Shell>
        <Projects />
      </Shell>
    );
  },
});

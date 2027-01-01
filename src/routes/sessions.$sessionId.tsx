import { createFileRoute } from "@tanstack/react-router";
import { Shell } from "@/components/studio/shell";
import { Workspace } from "@/components/studio/workspace";

export const Route = createFileRoute("/sessions/$sessionId")({
  component: function SessionPage() {
    const { sessionId } = Route.useParams();
    return (
      <Shell>
        <Workspace sessionId={sessionId} />
      </Shell>
    );
  },
});

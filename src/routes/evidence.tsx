import { createFileRoute } from "@tanstack/react-router";
import { EvidencePage } from "@/components/studio/evidence-page";
import { Shell } from "@/components/studio/shell";

export const Route = createFileRoute("/evidence")({
  component: function EvidenceRoute() {
    return (
      <Shell>
        <EvidencePage />
      </Shell>
    );
  },
});

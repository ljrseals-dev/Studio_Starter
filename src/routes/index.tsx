import { createFileRoute } from "@tanstack/react-router";
import { Dashboard } from "@/components/studio/dashboard";
import { Shell } from "@/components/studio/shell";

export const Route = createFileRoute("/")({
  component: function Home() {
    return (
      <Shell>
        <Dashboard />
      </Shell>
    );
  },
});

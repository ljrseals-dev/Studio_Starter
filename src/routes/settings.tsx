import { createFileRoute } from "@tanstack/react-router";
import { SettingsPage } from "@/components/studio/settings-page";
import { Shell } from "@/components/studio/shell";

export const Route = createFileRoute("/settings")({
  component: function SettingsRoute() {
    return (
      <Shell>
        <SettingsPage />
      </Shell>
    );
  },
});

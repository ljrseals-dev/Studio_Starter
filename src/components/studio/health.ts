import { useEffect, useState } from "react";
import { getRuntimeHealth, type RuntimeHealth } from "@/lib/studio/api";

export function useRuntimeHealth() {
  const [health, setHealth] = useState<RuntimeHealth | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    getRuntimeHealth()
      .then((value) => {
        if (live) setHealth(value);
      })
      .catch((reason: unknown) => {
        if (live) setError(reason instanceof Error ? reason.message : "Runtime health check failed.");
      });
    return () => {
      live = false;
    };
  }, []);

  return { health, error };
}

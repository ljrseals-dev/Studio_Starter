import { useState } from "react";
import { APPLE_CIDER_PIN, CAPABILITIES, INTERAX_PIN } from "@/lib/studio/capabilities";
import { emptyDb } from "@/lib/studio/defaults";
import { useStudio } from "@/lib/studio/store";
import { useRuntimeHealth } from "./health";
import { Panel } from "./ui";

const CAPABILITY_COPY: { key: keyof typeof CAPABILITIES; label: string }[] = [
  { key: "sessionLifecycle", label: "Session lifecycle" },
  { key: "delegations", label: "Delegations" },
  { key: "statusProjection", label: "Status projection" },
  { key: "eventDelivery", label: "Event trace" },
  { key: "toolInvocation", label: "Allow-listed tools" },
  { key: "cancellation", label: "Stop" },
  { key: "pauseResume", label: "Pause and resume" },
  { key: "evidenceLog", label: "Local evidence log" },
  { key: "dualReview", label: "Dual review before verification" },
  { key: "voice", label: "Interax voice" },
  { key: "a2a", label: "A2A adapter" },
  { key: "renderboard", label: "Renderboard HTML" },
  { key: "appleCiderEvidenceStore", label: "Apple Cider EvidenceStore" },
  { key: "codingAgentRunner", label: "Coding-agent runner" },
  { key: "shell", label: "Shell tools" },
  { key: "filesystem", label: "Filesystem tools" },
  { key: "networkTools", label: "Network tools" },
];

export function SettingsPage() {
  const db = useStudio((state) => state.db);
  const update = useStudio((state) => state.update);
  const setDb = useStudio((state) => state.setDb);
  const { health, error } = useRuntimeHealth();
  const [confirmClear, setConfirmClear] = useState(false);
  const xai = db.providers.find((provider) => provider.id === "xai");
  const local = db.providers.find((provider) => provider.id === "studio-local");

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <header>
        <p className="text-xs tracking-[0.16em] text-primary uppercase">Runtime</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">What this studio can actually do</h1>
        <p className="mt-3 max-w-2xl text-muted">
          Unsupported integrations stay off. The app does not pretend an upstream service ran.
        </p>
      </header>
      {error ? <p className="text-sm text-danger">{error}</p> : null}

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Providers">
          <div className="flex flex-col gap-4">
            <label className="flex min-h-11 items-center justify-between gap-3 text-sm">
              <span>
                Local harness
                <span className="mt-1 block text-muted">Always deterministic. No network call.</span>
              </span>
              <input
                type="checkbox"
                checked={local?.enabled ?? false}
                onChange={(event) =>
                  update((current) => ({
                    ...current,
                    providers: current.providers.map((provider) =>
                      provider.id === "studio-local" ? { ...provider, enabled: event.target.checked } : provider,
                    ),
                  }))
                }
              />
            </label>
            <label className="flex min-h-11 items-center justify-between gap-3 text-sm">
              <span>
                Grok 4.5
                <span className="mt-1 block text-muted">
                  {health?.providers.find((item) => item.id === "xai")?.healthy
                    ? "Runtime key is present. It is never shown or exported."
                    : "Runtime reports the model is unavailable."}
                </span>
              </span>
              <input
                type="checkbox"
                checked={xai?.enabled ?? false}
                onChange={(event) =>
                  update((current) => ({
                    ...current,
                    providers: current.providers.map((provider) =>
                      provider.id === "xai" ? { ...provider, enabled: event.target.checked } : provider,
                    ),
                  }))
                }
              />
            </label>
          </div>
        </Panel>
        <Panel title="Provenance">
          <dl className="flex flex-col gap-3 text-sm">
            <div>
              <dt className="text-muted">Interax pin</dt>
              <dd className="font-mono text-xs break-all">{INTERAX_PIN}</dd>
            </div>
            <div>
              <dt className="text-muted">Adapter</dt>
              <dd>Local work adapter. Upstream HTTP is not connected. Voice and A2A are not claimed.</dd>
            </div>
            <div>
              <dt className="text-muted">Apple Cider pin</dt>
              <dd className="font-mono text-xs break-all">{APPLE_CIDER_PIN}</dd>
            </div>
            <div>
              <dt className="text-muted">Evidence store</dt>
              <dd>{health?.appleCider.missing ?? "Checking the local evidence boundary."}</dd>
            </div>
            <div>
              <dt className="text-muted">Coding-agent</dt>
              <dd>{health?.codingAgent.reason ?? "Checking runner availability."}</dd>
            </div>
          </dl>
        </Panel>
      </div>

      <Panel title="Capabilities">
        <ul className="grid gap-2 sm:grid-cols-2">
          {CAPABILITY_COPY.map((item) => {
            const on = CAPABILITIES[item.key];
            return (
              <li key={item.key} className="flex items-center justify-between gap-3 rounded-lg border border-border px-3 py-3 text-sm">
                <span>{item.label}</span>
                <span className="font-mono text-xs text-muted">{on ? "On" : "Off"}</span>
              </li>
            );
          })}
        </ul>
      </Panel>

      <Panel title="Records">
        <p className="text-sm text-muted">
          Projects, sessions, traces, and evidence are stored in this browser. Reloading restores them. Clearing is permanent for this browser only.
        </p>
        <button
          className="btn btn-danger mt-4"
          type="button"
          onClick={() => {
            if (!confirmClear) {
              setConfirmClear(true);
              return;
            }
            setDb(emptyDb());
            setConfirmClear(false);
          }}
        >
          {confirmClear ? "Confirm clear records" : "Clear records"}
        </button>
      </Panel>
    </div>
  );
}

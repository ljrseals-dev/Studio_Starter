import { Link, useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { APPLE_CIDER_PIN, INTERAX_PIN } from "@/lib/studio/capabilities";
import { createId } from "@/lib/studio/defaults";
import { useStudio } from "@/lib/studio/store";
import { useRuntimeHealth } from "./health";
import { Field, Panel, Pill, formatWhen, statusLabel } from "./ui";

export function Dashboard() {
  const db = useStudio((state) => state.db);
  const update = useStudio((state) => state.update);
  const navigate = useNavigate();
  const { health, error } = useRuntimeHealth();
  const [name, setName] = useState("");
  const [brief, setBrief] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const recent = [...db.sessions].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)).slice(0, 5);

  function createProject(event: FormEvent) {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) {
      setFormError("Name the project before creating it.");
      return;
    }
    const now = new Date().toISOString();
    const id = createId("prj");
    update((current) => ({
      ...current,
      projects: [
        {
          id,
          name: trimmed.slice(0, 80),
          brief: brief.trim().slice(0, 400),
          createdAt: now,
          updatedAt: now,
        },
        ...current.projects,
      ],
    }));
    void navigate({ to: "/project/$projectId", params: { projectId: id } });
  }

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <header className="max-w-2xl">
        <p className="text-xs tracking-[0.16em] text-primary uppercase">Control room</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight md:text-4xl">Watch a run, not a mock.</h1>
        <p className="mt-3 text-muted">
          Configure agents, allow only the tools you mean to allow, and keep every decision in an evidence log.
          A hash identifies bytes. It does not mean the result was verified.
        </p>
      </header>

      <div className="grid gap-3 sm:grid-cols-3">
        <HealthCard
          label="Local harness"
          value="Ready"
          detail="Deterministic planner and sandboxed tools."
          status="completed"
        />
        <HealthCard
          label="Grok"
          value={health ? (health.providers.find((item) => item.id === "xai")?.healthy ? "Available" : "Unavailable") : "Checking"}
          detail={health?.providers.find((item) => item.id === "xai")?.healthy ? "grok-4.5, one plan call per run." : "Runs stay on the local harness until the runtime reports healthy."}
          status={health?.providers.find((item) => item.id === "xai")?.healthy ? "running" : undefined}
        />
        <HealthCard
          label="Interax adapter"
          value="Local"
          detail={`Pinned ${INTERAX_PIN.slice(0, 10)}. Upstream work service is not connected.`}
        />
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}

      <div className="grid gap-3 sm:grid-cols-4">
        <Metric label="Projects" value={db.projects.length} />
        <Metric label="Sessions" value={db.sessions.length} />
        <Metric label="Evidence" value={db.evidence.length} />
        <Metric label="Verified" value={db.verifications.length} />
      </div>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)]">
        <Panel title="Recent sessions">
          {recent.length === 0 ? (
            <p className="text-sm text-muted">
              No sessions yet. Create a project, add agents, and start a draft. Nothing here is a sample result.
            </p>
          ) : (
            <ul className="flex flex-col gap-2">
              {recent.map((session) => {
                const project = db.projects.find((item) => item.id === session.projectId);
                const verified = db.verifications.some((item) => item.sessionId === session.id);
                return (
                  <li key={session.id}>
                    <Link
                      to="/sessions/$sessionId"
                      params={{ sessionId: session.id }}
                      className="flex items-center justify-between gap-3 rounded-lg border border-border px-3 py-3 no-underline hover:bg-surface-2"
                    >
                      <span className="min-w-0">
                        <span className="block truncate text-sm">{session.title}</span>
                        <span className="block truncate text-xs text-muted">
                          {project?.name ?? "Missing project"} · {formatWhen(session.updatedAt)}
                        </span>
                      </span>
                      <span className="flex shrink-0 gap-2">
                        <Pill status={session.status}>{statusLabel(session.status)}</Pill>
                        {verified ? <Pill status="verified">Verified</Pill> : null}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>

        <Panel title="New project">
          <form className="flex flex-col gap-4" onSubmit={createProject}>
            <Field label="Name">
              <input className="field" value={name} maxLength={80} onChange={(event) => setName(event.target.value)} />
            </Field>
            <Field label="Brief" hint="What this project is for. Not a goal for a live run.">
              <textarea className="field" value={brief} maxLength={400} onChange={(event) => setBrief(event.target.value)} />
            </Field>
            {formError ? <p className="text-sm text-danger">{formError}</p> : null}
            <button className="btn btn-primary" type="submit">
              Create project
            </button>
          </form>
        </Panel>
      </div>

      <p className="text-xs text-muted">
        Apple Cider {APPLE_CIDER_PIN.slice(0, 10)} is not connected. Records stay in this browser.
      </p>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="panel px-4 py-3">
      <p className="text-xs tracking-[0.14em] text-muted uppercase">{label}</p>
      <p className="metric mt-2">{value}</p>
    </div>
  );
}

function HealthCard({
  label,
  value,
  detail,
  status,
}: {
  label: string;
  value: string;
  detail: string;
  status?: string;
}) {
  return (
    <article className="panel p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm text-muted">{label}</h2>
        <Pill status={status}>{value}</Pill>
      </div>
      <p className="mt-3 text-sm text-fg">{detail}</p>
    </article>
  );
}

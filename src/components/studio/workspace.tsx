import { Link } from "@tanstack/react-router";
import { Pause, Play, Square } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";
import { studioAction } from "@/lib/studio/api";
import { EVIDENCE_NOTE, createId } from "@/lib/studio/defaults";
import { statusProjection, type Action } from "@/lib/studio/orchestrator";
import { canVerify } from "@/lib/studio/review";
import { useStudio } from "@/lib/studio/store";
import type { ReviewRole } from "@/lib/studio/types";
import { Field, Panel, Pill, formatWhen, statusLabel } from "./ui";

export function Workspace({ sessionId }: { sessionId: string }) {
  const db = useStudio((state) => state.db);
  const setDb = useStudio((state) => state.setDb);
  const session = db.sessions.find((item) => item.id === sessionId);
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [role, setRole] = useState<ReviewRole>("review_falsifier");
  const [result, setResult] = useState<"PASS" | "FAIL">("PASS");
  const [note, setNote] = useState("");
  const hold = useRef<"pause" | "stop" | null>(null);

  if (!session) {
    return (
      <div className="mx-auto max-w-3xl">
        <h1 className="text-3xl font-semibold">Session not found</h1>
        <p className="mt-2 text-muted">It is not in the records stored in this browser.</p>
        <Link to="/projects" className="btn mt-4">
          Projects
        </Link>
      </div>
    );
  }

  const project = db.projects.find((item) => item.id === session.projectId);
  const agents = db.agents.filter((agent) => session.agentIds.includes(agent.id));
  const events = db.events.filter((event) => event.sessionId === session.id);
  const calls = db.toolCalls.filter((call) => call.sessionId === session.id);
  const artifacts = db.artifacts.filter((artifact) => artifact.sessionId === session.id);
  const evidence = db.evidence.filter((item) => item.sessionId === session.id);
  const reviews = db.reviews.filter((item) => item.sessionId === session.id);
  const verification = db.verifications.find((item) => item.sessionId === session.id);
  const projection = statusProjection(db, session.id);
  const verified = Boolean(verification);

  async function commit(action: Action) {
    const response = await studioAction({ data: { db: useStudio.getState().db, action } });
    setDb(response.db);
    if (!response.ok) setBanner(response.error ?? "The operation failed.");
    else setBanner(null);
    return response;
  }

  async function pump() {
    for (let step = 0; step < 12; step += 1) {
      const current = useStudio.getState().db.sessions.find((item) => item.id === sessionId);
      if (!current || current.status !== "running") return;
      const held = hold.current;
      if (held) {
        hold.current = null;
        await commit({ type: held, sessionId, token: createId("tok") });
        return;
      }
      setBanner("Stepping the runtime…");
      const advanced = await commit({ type: "step", sessionId, token: createId("tok") });
      if (!advanced.ok) return;
      await new Promise((resolve) => setTimeout(resolve, 240));
    }
  }

  async function run() {
    setBusy(true);
    hold.current = null;
    setBanner(null);
    try {
      const started = await commit({ type: "start", sessionId, token: createId("tok") });
      if (!started.ok) return;
      await pump();
    } catch (error) {
      setBanner(error instanceof Error ? error.message : "The run failed.");
    } finally {
      setBusy(false);
    }
  }

  async function resume() {
    setBusy(true);
    hold.current = null;
    try {
      const resumed = await commit({ type: "resume", sessionId, token: createId("tok") });
      if (!resumed.ok) return;
      await pump();
    } catch (error) {
      setBanner(error instanceof Error ? error.message : "Resume failed.");
    } finally {
      setBusy(false);
    }
  }

  async function control(type: "pause" | "stop") {
    if (busy) {
      hold.current = type;
      setBanner(type === "pause" ? "Pausing after the current step." : "Stopping after the current step.");
      return;
    }
    setBusy(true);
    try {
      await commit({ type, sessionId, token: createId("tok") });
    } catch (error) {
      setBanner(error instanceof Error ? error.message : "Control failed.");
    } finally {
      setBusy(false);
    }
  }

  async function recordReview(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    try {
      await commit({
        type: "review",
        sessionId,
        token: createId("tok"),
        role,
        result,
        note,
      });
      setNote("");
    } catch (error) {
      setBanner(error instanceof Error ? error.message : "Review was not recorded.");
    } finally {
      setBusy(false);
    }
  }

  async function verify() {
    setBusy(true);
    try {
      await commit({ type: "verify", sessionId, token: createId("tok") });
    } catch (error) {
      setBanner(error instanceof Error ? error.message : "Verification was not recorded.");
    } finally {
      setBusy(false);
    }
  }

  const exportRecord = () => {
    const payload = {
      session,
      projection,
      events,
      toolCalls: calls,
      artifacts,
      evidence,
      reviews,
      verification: verification ?? null,
      notice: EVIDENCE_NOTE,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${session.id}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  };

  const latest = events[events.length - 1];

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-5">
      <header className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div className="min-w-0">
          <Link
            to="/project/$projectId"
            params={{ projectId: session.projectId }}
            className="text-sm text-muted no-underline"
          >
            {project?.name ?? "Project"}
          </Link>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">{session.title}</h1>
          <div className="mt-3 flex flex-wrap gap-2">
            <Pill status={session.status}>{statusLabel(session.status)}</Pill>
            <Pill>{session.providerId === "xai" ? "Grok 4.5" : "Local harness"}</Pill>
            {verified ? <Pill status="verified">Verified</Pill> : <Pill>Not verified</Pill>}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn btn-primary" type="button" onClick={() => void run()} disabled={busy || session.status !== "draft"}>
            <Play className="size-4" aria-hidden="true" />
            Run
          </button>
          <button className="btn" type="button" onClick={() => void resume()} disabled={busy || session.status !== "paused"}>
            Resume
          </button>
          <button className="btn" type="button" onClick={() => void control("pause")} disabled={session.status !== "running" && !busy}>
            <Pause className="size-4" aria-hidden="true" />
            Pause
          </button>
          <button
            className="btn btn-danger"
            type="button"
            onClick={() => void control("stop")}
            disabled={session.status !== "running" && session.status !== "paused" && !busy}
          >
            <Square className="size-4" aria-hidden="true" />
            Stop
          </button>
          <button className="btn btn-quiet" type="button" onClick={exportRecord}>
            Export
          </button>
        </div>
      </header>

      <p className="text-sm text-muted" aria-live="polite">
        {banner || latest?.message || "Draft. No events until you run it."}
      </p>
      {session.error ? <p className="text-sm text-danger">{session.error}</p> : null}

      <div className="grid gap-4 xl:grid-cols-[16rem_minmax(0,1fr)_18rem]">
        <div className="flex flex-col gap-4">
          <Panel title="Goal">
            <p className="text-sm whitespace-pre-wrap">{session.goal}</p>
          </Panel>
          <Panel title="Agents">
            <ul className="flex flex-col gap-2">
              {agents.map((agent) => (
                <li key={agent.id} className="text-sm">
                  <span className="font-medium">{agent.name}</span>
                  <span className="mt-0.5 block text-muted">{agent.role}</span>
                </li>
              ))}
            </ul>
          </Panel>
          <Panel title="Allow-list">
            {session.scope.tools.length === 0 ? (
              <p className="text-sm text-muted">No tools. Shell, filesystem, and network stay denied.</p>
            ) : (
              <ul className="flex flex-col gap-1 font-mono text-xs">
                {session.scope.tools.map((tool) => (
                  <li key={tool}>{tool}</li>
                ))}
              </ul>
            )}
          </Panel>
          <Panel title="Status projection">
            <p className="font-mono text-xs text-muted">
              request {projection?.requests[0]?.request_id}
              <br />
              state {projection?.requests[0]?.state}
              {projection?.paused ? " · paused" : ""}
            </p>
          </Panel>
        </div>

        <Panel title="Events">
          {events.length === 0 ? (
            <p className="text-sm text-muted">The trace is empty. Running the session is the only way events appear.</p>
          ) : (
            <ol className="flex max-h-[36rem] flex-col gap-3 overflow-auto pr-1">
              {events.map((event) => (
                <li key={event.id} className="border-b border-border pb-3">
                  <div className="flex items-baseline justify-between gap-3">
                    <span className="font-mono text-xs text-primary">
                      {String(event.seq).padStart(2, "0")} {event.kind}
                    </span>
                    <time className="font-mono text-xs text-muted" dateTime={event.at}>
                      {formatWhen(event.at)}
                    </time>
                  </div>
                  <p className="mt-1 text-sm">{event.message}</p>
                </li>
              ))}
            </ol>
          )}
        </Panel>

        <div className="flex flex-col gap-4">
          <Panel title="Tool calls">
            {calls.length === 0 ? (
              <p className="text-sm text-muted">No tool calls.</p>
            ) : (
              <ul className="flex flex-col gap-3">
                {calls.map((call) => (
                  <li key={call.id} className="text-sm">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs">{call.tool}</span>
                      <Pill status={call.decision}>{call.decision}</Pill>
                    </div>
                    <p className="mt-1 text-muted">{call.reason}</p>
                    {call.result !== undefined ? (
                      <pre className="mt-2 overflow-auto rounded-lg bg-bg p-2 font-mono text-xs">{JSON.stringify(call.result, null, 2)}</pre>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </Panel>

          <Panel title="Evidence">
            {evidence.length === 0 ? (
              <p className="text-sm text-muted">No evidence yet. Completion writes one record. That record is not a review.</p>
            ) : (
              <ul className="flex flex-col gap-3">
                {evidence.map((item) => (
                  <li key={item.id}>
                    <p className="font-mono text-xs break-all">{item.sha256}</p>
                    <p className="mt-1 text-sm text-muted">{item.note}</p>
                  </li>
                ))}
              </ul>
            )}
            {artifacts.map((artifact) => (
              <details key={artifact.id} className="mt-3">
                <summary className="cursor-pointer text-sm">{artifact.name}</summary>
                <pre className="mt-2 max-h-64 overflow-auto rounded-lg bg-bg p-2 font-mono text-xs whitespace-pre-wrap">
                  {artifact.body}
                </pre>
              </details>
            ))}
          </Panel>

          <Panel title="Review">
            <p className="mb-3 text-sm text-muted">
              {verified
                ? `Verified ${formatWhen(verification!.at)} because both review roles recorded PASS.`
                : "Not verified. Both the falsifier and the attack validator must record PASS."}
            </p>
            <ul className="mb-3 flex flex-col gap-2">
              {reviews.map((review) => (
                <li key={review.id} className="text-sm">
                  <span className="font-mono text-xs">{review.role}</span> {review.result}
                  {review.note ? <span className="mt-1 block text-muted">{review.note}</span> : null}
                </li>
              ))}
            </ul>
            <form className="flex flex-col gap-3" onSubmit={(event) => void recordReview(event)}>
              <Field label="Role">
                <select className="field" value={role} onChange={(event) => setRole(event.target.value as ReviewRole)}>
                  <option value="review_falsifier">Falsifier</option>
                  <option value="review_attack_validator">Attack validator</option>
                </select>
              </Field>
              <Field label="Result">
                <select className="field" value={result} onChange={(event) => setResult(event.target.value as "PASS" | "FAIL")}>
                  <option value="PASS">PASS</option>
                  <option value="FAIL">FAIL</option>
                </select>
              </Field>
              <Field label="Note">
                <textarea className="field" value={note} maxLength={500} onChange={(event) => setNote(event.target.value)} />
              </Field>
              <button className="btn" type="submit" disabled={busy}>
                Record review
              </button>
            </form>
            <button className="btn btn-primary mt-3" type="button" onClick={() => void verify()} disabled={busy || !canVerify(reviews) || verified}>
              Record verification
            </button>
          </Panel>
        </div>
      </div>
    </div>
  );
}

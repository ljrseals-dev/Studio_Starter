import { Link } from "@tanstack/react-router";
import { EVIDENCE_NOTE } from "@/lib/studio/defaults";
import { useStudio } from "@/lib/studio/store";
import { Panel, formatWhen } from "./ui";

export function EvidencePage() {
  const db = useStudio((state) => state.db);

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <header>
        <p className="text-xs tracking-[0.16em] text-primary uppercase">Evidence</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">Append-only records</h1>
        <p className="mt-3 max-w-2xl text-muted">{EVIDENCE_NOTE}</p>
      </header>
      {db.evidence.length === 0 ? (
        <div className="panel p-6">
          <p>No evidence records.</p>
          <p className="mt-2 text-sm text-muted">Finish a real session to write one. There is no sample hash on this page.</p>
        </div>
      ) : (
        <ul className="flex flex-col gap-3">
          {db.evidence.map((item) => {
            const session = db.sessions.find((entry) => entry.id === item.sessionId);
            const verified = db.verifications.some((entry) => entry.sessionId === item.sessionId);
            return (
              <li key={item.id}>
                <Panel title={item.operation}>
                  <p className="font-mono text-xs break-all">{item.sha256}</p>
                  <p className="mt-2 text-sm text-muted">{item.note}</p>
                  <p className="mt-3 text-sm">
                    {verified ? "A separate verification record exists for this session." : "No verification record for this session."}
                  </p>
                  <p className="mt-2 text-xs text-muted">{formatWhen(item.createdAt)}</p>
                  {session ? (
                    <Link to="/sessions/$sessionId" params={{ sessionId: session.id }} className="btn mt-3">
                      {session.title}
                    </Link>
                  ) : (
                    <p className="mt-3 text-sm text-danger">Originating session is missing.</p>
                  )}
                </Panel>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

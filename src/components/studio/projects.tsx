import { Link } from "@tanstack/react-router";
import { useStudio } from "@/lib/studio/store";
import { formatWhen } from "./ui";

export function Projects() {
  const db = useStudio((state) => state.db);

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs tracking-[0.16em] text-primary uppercase">Projects</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Simulation projects</h1>
        </div>
        <Link to="/" className="btn">
          New project
        </Link>
      </header>
      {db.projects.length === 0 ? (
        <div className="panel p-6">
          <p className="text-lg">No projects in this browser.</p>
          <p className="mt-2 max-w-xl text-sm text-muted">
            A project holds agents and draft sessions. Creating one does not start a model or write evidence.
          </p>
        </div>
      ) : (
        <ul className="grid gap-3 md:grid-cols-2">
          {db.projects.map((project) => {
            const agents = db.agents.filter((agent) => agent.projectId === project.id).length;
            const sessions = db.sessions.filter((session) => session.projectId === project.id).length;
            return (
              <li key={project.id}>
                <Link
                  to="/project/$projectId"
                  params={{ projectId: project.id }}
                  className="panel block p-4 no-underline hover:bg-surface-2"
                >
                  <h2 className="text-lg font-medium">{project.name}</h2>
                  <p className="mt-2 min-h-12 text-sm text-muted">{project.brief || "No brief."}</p>
                  <p className="mt-3 font-mono text-xs text-muted">
                    {agents} agents · {sessions} sessions · {formatWhen(project.updatedAt)}
                  </p>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

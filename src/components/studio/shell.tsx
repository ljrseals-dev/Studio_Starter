import { Link, useRouterState } from "@tanstack/react-router";
import { FolderKanban, LayoutDashboard, ScrollText, Shield } from "lucide-react";
import { useEffect, type ReactNode } from "react";
import { useStudio } from "@/lib/studio/store";

const LINKS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/projects", label: "Projects", icon: FolderKanban },
  { to: "/evidence", label: "Evidence", icon: ScrollText },
  { to: "/settings", label: "Runtime", icon: Shield },
] as const;

function isActive(pathname: string, to: string) {
  if (to === "/") return pathname === "/";
  return pathname === to || pathname.startsWith(`${to}/`);
}

export function Shell({ children }: { children: ReactNode }) {
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const ready = useStudio((state) => state.ready);
  const hydrate = useStudio((state) => state.hydrate);

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  return (
    <div className="min-h-screen md:grid md:grid-cols-[15.5rem_minmax(0,1fr)]">
      <aside className="border-b border-border bg-surface md:min-h-screen md:border-r md:border-b-0">
        <div className="flex items-center gap-3 px-4 py-4 md:px-5 md:py-6">
          <img src="/favicon.svg" alt="" className="size-9 shrink-0" />
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold tracking-tight">Simulation Studio</p>
            <p className="truncate text-xs text-muted">Scoped agent runs</p>
          </div>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:px-3 md:pb-6">
          {LINKS.map((link) => {
            const Icon = link.icon;
            const active = isActive(pathname, link.to);
            return (
              <Link
                key={link.to}
                to={link.to}
                className="nav-link whitespace-nowrap"
                data-active={active ? "true" : "false"}
                aria-current={active ? "page" : undefined}
              >
                <Icon className="size-4 shrink-0" aria-hidden="true" />
                {link.label}
              </Link>
            );
          })}
        </nav>
      </aside>
      <div className="min-w-0 px-4 py-5 md:px-8 md:py-8">
        {ready ? children : <p className="text-muted">Restoring studio records…</p>}
      </div>
    </div>
  );
}

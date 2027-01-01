import type { ProviderConfig, Scope, StudioDB } from "./types.ts";

export const EVIDENCE_NOTE =
  "SHA-256 identifies these exact bytes. It does not prove the content is true, complete, or reviewed.";

export function defaultProviders(): ProviderConfig[] {
  return [
    {
      id: "studio-local",
      enabled: true,
      model: "deterministic-work-harness",
      timeoutMs: 8000,
      maxTokens: 400,
    },
    {
      id: "xai",
      enabled: true,
      model: "grok-4.5",
      timeoutMs: 20000,
      maxTokens: 500,
    },
  ];
}

export function closedScope(tools: string[] = []): Scope {
  return { tools: [...tools], network: false, shell: false, filesystem: "none" };
}

export function emptyDb(): StudioDB {
  return {
    version: 1,
    projects: [],
    agents: [],
    providers: defaultProviders(),
    sessions: [],
    events: [],
    toolCalls: [],
    artifacts: [],
    evidence: [],
    reviews: [],
    verifications: [],
    notes: [],
  };
}

export function normalizeDb(input: StudioDB): StudioDB {
  const providers = defaultProviders().map(
    (provider) => input.providers?.find((item) => item.id === provider.id) ?? provider,
  );
  return {
    ...emptyDb(),
    ...input,
    version: 1,
    providers,
    projects: input.projects ?? [],
    agents: input.agents ?? [],
    sessions: input.sessions ?? [],
    events: input.events ?? [],
    toolCalls: input.toolCalls ?? [],
    artifacts: input.artifacts ?? [],
    evidence: input.evidence ?? [],
    reviews: input.reviews ?? [],
    verifications: input.verifications ?? [],
    notes: input.notes ?? [],
  };
}

export function createId(prefix: string): string {
  const bytes = crypto.getRandomValues(new Uint8Array(8));
  const hex = [...bytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${prefix}_${hex}`;
}

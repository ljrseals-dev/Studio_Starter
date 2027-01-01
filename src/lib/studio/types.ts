export const REGISTERED_TOOLS = ["clock.now", "calc.eval", "notes.search", "notes.write"] as const;

export type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue };

export type AgentRole = "planner" | "specialist" | "review_falsifier" | "review_attack_validator";

export type ReviewRole = "review_falsifier" | "review_attack_validator";

export type ProviderId = "studio-local" | "xai";

export type SessionStatus = "draft" | "running" | "paused" | "completed" | "failed" | "stopped";

export type Scope = {
  tools: string[];
  network: boolean;
  shell: boolean;
  filesystem: "none" | "read" | "write";
};

export type PlanStep =
  | { kind: "note"; text: string }
  | { kind: "tool"; tool: string; args: Record<string, string> };

export type Project = {
  id: string;
  name: string;
  brief: string;
  createdAt: string;
  updatedAt: string;
};

export type Agent = {
  id: string;
  projectId: string;
  name: string;
  role: AgentRole;
  instructions: string;
};

export type ProviderConfig = {
  id: ProviderId;
  enabled: boolean;
  model: string;
  timeoutMs: number;
  maxTokens: number;
};

export type Session = {
  id: string;
  projectId: string;
  title: string;
  goal: string;
  status: SessionStatus;
  providerId: ProviderId;
  agentIds: string[];
  scope: Scope;
  delegationId?: string;
  plan: PlanStep[];
  cursor: number;
  lastToken?: string;
  error?: string;
  createdAt: string;
  updatedAt: string;
};

export type StudioEvent = {
  id: string;
  sessionId: string;
  seq: number;
  at: string;
  kind: string;
  message: string;
  agentId?: string;
};

export type ToolCallRecord = {
  id: string;
  sessionId: string;
  seq: number;
  tool: string;
  args: Record<string, string>;
  decision: "allow" | "deny";
  reason: string;
  result?: JsonValue;
  at: string;
};

export type Artifact = {
  id: string;
  sessionId: string;
  name: string;
  mediaType: string;
  body: string;
  createdAt: string;
};

export type EvidenceRecord = {
  id: string;
  sessionId: string;
  artifactId: string;
  operation: string;
  sha256: string;
  createdAt: string;
  note: string;
};

export type ReviewRecord = {
  id: string;
  sessionId: string;
  role: ReviewRole;
  result: "PASS" | "FAIL";
  note: string;
  at: string;
};

export type VerificationRecord = {
  id: string;
  sessionId: string;
  at: string;
  basis: string;
};

export type Note = {
  id: string;
  sessionId: string;
  body: string;
  at: string;
};

export type StudioDB = {
  version: 1;
  projects: Project[];
  agents: Agent[];
  providers: ProviderConfig[];
  sessions: Session[];
  events: StudioEvent[];
  toolCalls: ToolCallRecord[];
  artifacts: Artifact[];
  evidence: EvidenceRecord[];
  reviews: ReviewRecord[];
  verifications: VerificationRecord[];
  notes: Note[];
};

export type ModelRequest = {
  model: string;
  maxTokens: number;
  timeoutMs: number;
  system: string;
  user: string;
};

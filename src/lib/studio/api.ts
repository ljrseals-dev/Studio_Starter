import { createServerFn } from "@tanstack/react-start";
import { APPLE_CIDER_PIN, CAPABILITIES, INTERAX_PIN } from "./capabilities.ts";
import { applyAction, type Action } from "./orchestrator.ts";
import type { StudioDB } from "./types.ts";

export type RuntimeHealth = {
  studio: "simulation-studio";
  interax: {
    pinnedCommit: string;
    integration: "local-work-adapter";
    upstreamConnected: false;
    capabilities: typeof CAPABILITIES;
  };
  appleCider: {
    preferredCommit: string;
    connected: false;
    evidenceStore: "local-sha256-log";
    missing: string;
  };
  codingAgent: { available: false; reason: string };
  providers: { id: "studio-local" | "xai"; model: string; healthy: boolean; live: boolean }[];
};

export const getRuntimeHealth = createServerFn({ method: "GET" }).handler(async (): Promise<RuntimeHealth> => {
  const live = Boolean(process.env.XAI_API_KEY);
  return {
    studio: "simulation-studio",
    interax: {
      pinnedCommit: INTERAX_PIN,
      integration: "local-work-adapter",
      upstreamConnected: false,
      capabilities: CAPABILITIES,
    },
    appleCider: {
      preferredCommit: APPLE_CIDER_PIN,
      connected: false,
      evidenceStore: "local-sha256-log",
      missing:
        "Apple Cider is not installed. This log is a local SHA-256 evidence record, not Apple Cider EvidenceStore, and it cannot mark a work order VERIFIED.",
    },
    codingAgent: {
      available: false,
      reason: "The Coding-agent runner is not installed in this runtime.",
    },
    providers: [
      { id: "studio-local", model: "deterministic-work-harness", healthy: true, live: false },
      { id: "xai", model: "grok-4.5", healthy: live, live },
    ],
  };
});

type ActionInput = { db: StudioDB; action: Action };

function readAction(input: unknown): ActionInput {
  if (!input || typeof input !== "object") throw new Error("Bad request.");
  const data = input as Partial<ActionInput>;
  if (!data.db || data.db.version !== 1 || !Array.isArray(data.db.sessions)) throw new Error("Bad request.");
  const action = data.action;
  if (!action || typeof action !== "object") throw new Error("Bad request.");
  if (typeof action.sessionId !== "string" || typeof action.token !== "string" || typeof action.type !== "string") {
    throw new Error("Bad request.");
  }
  return { db: data.db, action };
}

async function completeWithXai(request: {
  maxTokens: number;
  timeoutMs: number;
  system: string;
  user: string;
}): Promise<string | { error: string }> {
  const apiKey = process.env.XAI_API_KEY;
  if (!apiKey) return { error: "xAI runtime is not available. No tools were run." };
  try {
    const response = await fetch("https://api.x.ai/v1/chat/completions", {
      method: "POST",
      signal: AbortSignal.timeout(request.timeoutMs),
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${apiKey}`,
      },
      body: JSON.stringify({
        model: "grok-4.5",
        max_tokens: request.maxTokens,
        temperature: 0,
        messages: [
          { role: "system", content: request.system },
          { role: "user", content: request.user },
        ],
      }),
    });
    if (response.status === 429) return { error: "xAI rate limited the request. No tools were run." };
    if (!response.ok) return { error: `xAI request failed (${response.status}). No tools were run.` };
    const body = (await response.json()) as {
      choices?: { message?: { content?: unknown } }[];
    };
    const content = body.choices?.[0]?.message?.content;
    if (typeof content !== "string" || !content.trim()) {
      return { error: "xAI returned an empty plan. No tools were run." };
    }
    return content.slice(0, 8000);
  } catch {
    return { error: "xAI could not be reached. No tools were run." };
  }
}

export const studioAction = createServerFn({ method: "POST" })
  .validator(readAction)
  .handler(async ({ data }) => {
    const now = new Date().toISOString();
    if (data.action.type === "start") {
      const session = data.db.sessions.find((item) => item.id === data.action.sessionId);
      if (session?.providerId === "xai" && !process.env.XAI_API_KEY) {
        return {
          ok: false as const,
          error: "xAI runtime is not available. The session was not started.",
          db: data.db,
        };
      }
    }

    const first = await applyAction(data.db, data.action, now);
    if (!first.needsModel || !first.modelRequest || data.action.type !== "step") {
      return { ok: first.ok, error: first.error, db: first.db };
    }

    const text = await completeWithXai(first.modelRequest);
    const second = await applyAction(
      data.db,
      { type: "step", sessionId: data.action.sessionId, token: data.action.token, modelText: text },
      now,
    );
    return { ok: second.ok, error: second.error, db: second.db };
  });

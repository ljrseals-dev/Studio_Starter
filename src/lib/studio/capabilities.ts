/** Pinned from the attached Interax archive (Open-Interaction-Lab/Interax). */
export const INTERAX_PIN = "905e1b61b9755439c98855ca504acc2728f3ee9a";

/** Pinned Apple Cider EvidenceStore commit recorded by Studio Starter. Not installed here. */
export const APPLE_CIDER_PIN = "5a613ad596a0fb662323187a93a638e64ca7d3ab";

export const CAPABILITIES = {
  sessionLifecycle: true,
  delegations: true,
  statusProjection: true,
  eventDelivery: true,
  toolInvocation: true,
  cancellation: true,
  pauseResume: true,
  evidenceLog: true,
  dualReview: true,
  voice: false,
  a2a: false,
  renderboard: false,
  appleCiderEvidenceStore: false,
  codingAgentRunner: false,
  shell: false,
  filesystem: false,
  networkTools: false,
} as const;

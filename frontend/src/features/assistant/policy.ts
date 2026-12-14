// Browser transport/resource safeguards, not server business limits.
export const assistantTransport = Object.freeze({
  deadlineMs: 360_000,
  maxFrameChars: 65_536,
  maxStreamChars: 1_048_576,
  maxFrames: 1_024,
  pollIntervalMs: 5_000,
  maxAutomaticPolls: 12,
  maxLocalRecents: 12,
});

import { z } from './validation-policy';
export const errorEnvelope = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    details: z.array(
      z.object({
        location: z.enum(['body', 'path', 'query', 'header', 'request']),
        reason: z.enum(['required', 'invalid']),
      }),
    ),
  }),
  request_id: z.string().uuid(),
});
export type ErrorCode = string;
const messages: Record<string, string> = {
  INVALID_PERIOD: 'Choose a valid UTC reporting period.',
  OPERATIONS_UNAVAILABLE: 'Campaign changes are awaiting verified backend and live prerequisites.',
  ANALYSIS_UNAVAILABLE: 'Paid diagnosis is awaiting provider setup and verified AI cost controls.',
  REVIEW_UNAVAILABLE:
    'Full proposal review is unavailable. A fresh same-session response is required.',
  REVIEW_CHANGED: 'The available proposal no longer matches this review. Refresh its status.',
  GENERATION_UNAVAILABLE: 'AI generation is awaiting provider setup and verified cost controls.',
  PUBLICATION_UNAVAILABLE:
    'Publication is awaiting complete review access and verified backend safety.',
  INVALID_AI_OUTPUT: 'The AI response could not be validated. No complete review is available.',
  UNAUTHENTICATED: 'Your session has expired. Sign in through Maroc Affiliate to continue.',
  FORBIDDEN: 'You do not have permission to access this resource.',
  RESOURCE_NOT_FOUND: 'This resource is unavailable or no longer accessible.',
  STATE_CONFLICT: 'The resource changed. Refresh its status before continuing.',
  VALIDATION_FAILED: 'The request could not be accepted. Check the available details.',
  RATE_LIMITED: 'The request limit was reached. Wait before trying again.',
  AI_BUDGET_EXCEEDED:
    'The AI allowance is unavailable. Other workspace features remain accessible.',
  META_WRITES_DISABLED: 'Meta changes are temporarily disabled by an administrator.',
  DEPENDENCY_UNAVAILABLE: 'A required service is unavailable. Try a refresh later.',
  UPSTREAM_TIMEOUT: 'The connected service did not respond in time.',
  UPSTREAM_INVALID_RESPONSE: 'The connected service returned an unexpected response.',
  INTERNAL_ERROR:
    'The request could not be completed. Check the resource status before another action.',
  NETWORK_ERROR:
    'Could not reach the API. Check your connection and the application’s browser access.',
  TIMEOUT: 'The request took too long. Check the resource status before another action.',
  INVALID_RESPONSE:
    'The API returned an unexpected response. Please contact your platform administrator.',
  CANCELLED:
    'The request was stopped. An action already received by the server may still complete.',
};
export class ApiError extends Error {
  constructor(
    readonly code: ErrorCode,
    readonly status = 0,
    readonly requestId?: string,
    readonly details: { location: string; reason: string }[] = [],
  ) {
    super(messages[code] ?? 'The request could not be completed. Please try a refresh.');
    this.name = 'ApiError';
  }
}
export function readRetry(attempt: number, error: unknown) {
  return (
    attempt < 1 &&
    error instanceof ApiError &&
    [
      'NETWORK_ERROR',
      'TIMEOUT',
      'DEPENDENCY_UNAVAILABLE',
      'UPSTREAM_TIMEOUT',
      'UPSTREAM_INVALID_RESPONSE',
    ].includes(error.code)
  );
}

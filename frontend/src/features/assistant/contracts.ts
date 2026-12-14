import { z } from '../../shared/api/validation-policy';
import { campaignSchema, uuid } from '../../shared/api/schemas';
import { analyticsSchema } from '../analytics/contracts';
import { aiProposal, draftStatus, objective } from '../proposals/contracts';
import { utcDay } from '../../shared/ui/dates';
import { ApiError, errorEnvelope } from '../../shared/api/errors';
import { safeJson } from '../../shared/api/client';
import type { SseFrame } from './sse';
const text = z.string().refine((value) => value.trim().length > 0);
export const intents = [
  'explain_campaign',
  'inspect_metrics',
  'list_recommendations',
  'start_proposal',
] as const;
export const intentSchema = z.enum(intents);
export const proposalInput = z
  .object({
    product_id: uuid,
    creative_id: uuid,
    ad_account_id: z.string().min(1).max(255),
    objective,
    daily_budget_centimes: z.number().int().positive().safe(),
    locations: z.array(text).min(1),
  })
  .strict();
export const messageBody = z.discriminatedUnion('intent', [
  z.object({ intent: z.literal('explain_campaign'), text, campaign_id: uuid }).strict(),
  z
    .object({
      intent: z.literal('inspect_metrics'),
      text,
      campaign_id: uuid,
      date_start: utcDay,
      date_end: utcDay,
    })
    .strict()
    .refine((value) => value.date_start < value.date_end),
  z.object({ intent: z.literal('list_recommendations'), text, campaign_id: uuid }).strict(),
  z.object({ intent: z.literal('start_proposal'), text, proposal: proposalInput }).strict(),
]);
export type MessageBody = z.infer<typeof messageBody>;
export type Intent = MessageBody['intent'];
export const operationStatus = z.enum(['RUNNING', 'COMPLETED', 'FAILED']);
const time = z.string().datetime({ offset: true });
export const threadSchema = z.object({ thread_id: uuid, created_at: time, expires_at: time });
export const threadViewSchema = z.object({
  thread: threadSchema,
  messages: z.array(
    z.object({
      message_id: uuid,
      operation_id: uuid,
      role: z.enum(['user', 'assistant']),
      text: z.string(),
      created_at: time,
    }),
  ),
});
export const resultEnvelope = z.object({
  event: z.enum(['text', 'proposal_ready', 'recommendation_ready']),
  display: z.string(),
  data: z.record(z.string(), z.unknown()),
  executable: z.literal(false),
  approval_required: z.boolean(),
});
export const operationSchema = z
  .object({
    operation_id: uuid,
    thread_id: uuid,
    status: operationStatus,
    intent: intentSchema,
    result: resultEnvelope.nullable(),
    failure_code: z.string().nullable(),
    cost_allowance_centimes: z.number().int().nonnegative().safe(),
  })
  .superRefine((value, ctx) => {
    if (
      (value.status === 'COMPLETED' && (!value.result || value.failure_code !== null)) ||
      (value.status === 'FAILED' && (!value.failure_code || value.result !== null)) ||
      (value.status === 'RUNNING' && (value.result !== null || value.failure_code !== null))
    )
      ctx.addIssue({ code: 'custom', message: 'Inconsistent operation receipt' });
  });
export type AssistantOperation = z.infer<typeof operationSchema>;
export type ThreadView = z.infer<typeof threadViewSchema>;
export const proposalResult = z.object({
  draft_id: uuid,
  status: draftStatus,
  version: z.number().int().positive().safe(),
  proposal: aiProposal,
});
export const adviceResult = z.object({
  items: z.array(
    z.object({
      run_id: uuid,
      status: z.enum(['RUNNING', 'COMPLETED', 'INSUFFICIENT_DATA', 'FAILED']),
      signal: z.string().nullable(),
    }),
  ),
  next_cursor: uuid.nullable(),
});
export type DecodedResult =
  | { kind: 'campaign'; value: z.infer<typeof campaignSchema> }
  | { kind: 'metrics'; value: z.infer<typeof analyticsSchema> }
  | { kind: 'advice'; value: z.infer<typeof adviceResult>; campaignId?: string }
  | { kind: 'proposal'; value: z.infer<typeof proposalResult> };
export function decodeResult(
  intent: Intent,
  result: z.infer<typeof resultEnvelope>,
  input?: MessageBody,
): DecodedResult {
  const expected =
    intent === 'start_proposal'
      ? 'proposal_ready'
      : intent === 'list_recommendations'
        ? 'recommendation_ready'
        : 'text';
  if (result.event !== expected || result.approval_required !== (intent === 'start_proposal'))
    throw new ApiError('INVALID_RESPONSE');
  try {
    if (intent === 'explain_campaign') {
      const value = campaignSchema.parse(result.data);
      if (input && 'campaign_id' in input && value.campaign_id !== input.campaign_id)
        throw new Error();
      return { kind: 'campaign', value };
    }
    if (intent === 'inspect_metrics') {
      const value = analyticsSchema.parse(result.data);
      if (
        input?.intent === 'inspect_metrics' &&
        (value.campaign_id !== input.campaign_id ||
          value.date_start !== input.date_start ||
          value.date_end !== input.date_end)
      )
        throw new Error();
      return { kind: 'metrics', value };
    }
    if (intent === 'list_recommendations')
      return {
        kind: 'advice',
        value: adviceResult.parse(result.data),
        campaignId: input?.intent === 'list_recommendations' ? input.campaign_id : undefined,
      };
    return { kind: 'proposal', value: proposalResult.parse(result.data) };
  } catch {
    throw new ApiError('INVALID_RESPONSE');
  }
}
const base = { operation_id: uuid, request_id: uuid };
export const eventSchema = z.discriminatedUnion('type', [
  z.object({
    ...base,
    type: z.literal('status'),
    data: z.object({ status: operationStatus, poll_required: z.boolean().optional() }),
  }),
  ...(['text', 'proposal_ready', 'recommendation_ready'] as const).map((type) =>
    z.object({ ...base, type: z.literal(type), data: resultEnvelope }),
  ),
  z.object({ ...base, type: z.literal('error'), data: errorEnvelope }),
  z.object({
    ...base,
    type: z.literal('done'),
    data: z.object({ status: operationStatus, poll_required: z.boolean() }),
  }),
]);
export function decodeFrame(frame: SseFrame, operationId?: string) {
  try {
    const value = eventSchema.parse(safeJson(frame.data));
    const split = frame.id.lastIndexOf(':');
    const sequence = frame.id.slice(split + 1);
    if (
      split < 0 ||
      frame.id.slice(0, split) !== value.operation_id ||
      !/^(0|[1-9][0-9]*)$/.test(sequence) ||
      !Number.isSafeInteger(Number(sequence)) ||
      frame.event !== value.type ||
      (operationId && operationId !== value.operation_id) ||
      (value.type === 'error' && value.data.request_id !== value.request_id)
    )
      throw new Error();
    return value;
  } catch {
    throw new ApiError('INVALID_RESPONSE');
  }
}

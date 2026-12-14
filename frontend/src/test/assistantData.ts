// Isolated synthetic data: never imported by the application entry.
import { campaign, campaignId, report, runId, windowRange } from './monitoringData';
import { requestId } from './fixtures';
import type { Intent, MessageBody } from '../features/assistant/contracts';
export const threadId = 'dddddddd-dddd-4ddd-8ddd-dddddddddddd';
export const operationId = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee';
export const notificationId = 'ffffffff-ffff-4fff-8fff-ffffffffffff';
export const nextNotificationId = 'abababab-abab-4bab-8bab-abababababab';
export const thread = {
  thread_id: threadId,
  created_at: '2026-10-01T12:00:00Z',
  expires_at: '2036-10-01T12:00:00Z',
};
export const proposal = {
  product_id: campaign.product_id,
  creative_id: '77777777-7777-4777-8777-777777777777',
  ad_account_id: 'act_fixture',
  objective: 'SALES' as const,
  daily_budget_centimes: 7500,
  locations: ['MA'],
};
export const bodies = {
  explain_campaign: {
    intent: 'explain_campaign',
    text: 'Explain persisted status',
    campaign_id: campaignId,
  },
  inspect_metrics: {
    intent: 'inspect_metrics',
    text: 'Inspect saved metrics',
    campaign_id: campaignId,
    ...windowRange,
  },
  list_recommendations: {
    intent: 'list_recommendations',
    text: 'Read saved advice',
    campaign_id: campaignId,
  },
  start_proposal: { intent: 'start_proposal', text: 'Use authorized facts', proposal },
} satisfies Record<Intent, MessageBody>;
export function result(intent: Intent, display = 'Saved fixture evidence · مرحبا') {
  const data =
    intent === 'explain_campaign'
      ? campaign
      : intent === 'inspect_metrics'
        ? report
        : intent === 'list_recommendations'
          ? {
              items: [{ run_id: runId, status: 'COMPLETED', signal: 'POSITIVE_CONTRIBUTION' }],
              next_cursor: null,
            }
          : {
              draft_id: campaignId,
              status: 'DRAFT',
              version: 1,
              proposal: {
                objective: 'SALES',
                daily_budget_centimes: 7500,
                currency: 'MAD',
                targeting: { locations: ['MA'] },
                creative_id: proposal.creative_id,
                headline: 'A grounded fixture concept',
                primary_text: 'Only authoritative fixture details.',
                call_to_action: 'SHOP_NOW',
                explanation: 'Fixture context supports this concept.',
                evidence: ['fixture-source'],
                prompt_version: 'fixture-prompt',
                model_version: 'fixture-model',
              },
            };
  return {
    event:
      intent === 'start_proposal'
        ? ('proposal_ready' as const)
        : intent === 'list_recommendations'
          ? ('recommendation_ready' as const)
          : ('text' as const),
    display,
    data,
    executable: false as const,
    approval_required: intent === 'start_proposal',
  };
}
export function frame(kind: string, data: unknown, sequence = 0, op = operationId) {
  return `id: ${op}:${sequence}\nevent: ${kind}\ndata: ${JSON.stringify({ type: kind, operation_id: op, request_id: requestId, data })}\n\n`;
}
export function stream(intent: Intent, display?: string) {
  const answer = result(intent, display);
  return (
    frame('status', { status: 'RUNNING' }) +
    frame(answer.event, answer, 1) +
    frame('done', { status: 'COMPLETED', poll_required: false }, 2)
  );
}
export function receipt(intent: Intent, status = 'COMPLETED') {
  return {
    operation_id: operationId,
    thread_id: threadId,
    status,
    intent,
    result: status === 'COMPLETED' ? result(intent) : null,
    failure_code: status === 'FAILED' ? 'RESOURCE_NOT_FOUND' : null,
    cost_allowance_centimes: 0,
  };
}
export const notification = {
  notification_id: notificationId,
  kind: 'RECOMMENDATION_AVAILABLE' as const,
  object_id: campaignId,
  created_at: '2026-10-11T12:00:00Z',
  read_at: null,
  message: 'A saved fixture recommendation needs review.',
};

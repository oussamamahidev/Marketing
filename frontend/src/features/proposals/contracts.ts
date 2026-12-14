import { z } from '../../shared/api/validation-policy';
import { uuid } from '../../shared/api/schemas';
export const objective = z.enum(['SALES', 'TRAFFIC', 'LEADS']);
const time = z.string().datetime({ offset: true });
const money = z.number().int().positive().safe();
export const draftStatus = z.enum([
  'DRAFT',
  'VALIDATED',
  'PENDING_APPROVAL',
  'APPROVED',
  'REJECTED',
  'EXECUTING',
  'PUBLISHED',
  'FAILED',
  'RECONCILIATION_REQUIRED',
]);
export const proposalSchema = z.object({
  draft_id: uuid,
  product_id: uuid,
  creative_id: uuid,
  ad_account_id: z.string().min(1),
  goal: z.string().min(1),
  budget_centimes: money,
  instructions: z.string(),
  status: draftStatus,
  version: z.number().int().positive().safe(),
  created_at: time,
  updated_at: time,
});
export const generateBody = z
  .object({
    product_id: uuid,
    creative_id: uuid,
    ad_account_id: z.string().min(1).max(255),
    objective,
    daily_budget_centimes: money,
    locations: z.array(z.string().trim().min(1)).min(1),
    instructions: z.string(),
  })
  .strict();
export const manualBody = z
  .object({
    product_id: uuid,
    creative_id: uuid,
    ad_account_id: z.string().min(1).max(255),
    goal: z.string().min(1).max(32),
    budget_centimes: money,
    instructions: z.string(),
  })
  .strict();
export const aiProposal = z
  .object({
    objective,
    daily_budget_centimes: money,
    currency: z.literal('MAD'),
    targeting: z.object({ locations: z.array(z.string().trim().min(1)).min(1) }).strict(),
    creative_id: uuid,
    headline: z.string().min(1),
    primary_text: z.string().min(1),
    call_to_action: z.enum(['SHOP_NOW', 'LEARN_MORE', 'CONTACT_US']),
    explanation: z.string().min(1),
    evidence: z.array(z.string().min(1)).min(1),
    prompt_version: z.string().min(1),
    model_version: z.string().min(1),
  })
  .strict();
export const generatedSchema = proposalSchema
  .extend({
    ai_proposal: aiProposal,
    ai_prompt_version: z.string().min(1),
    ai_model_version: z.string().min(1),
    ai_input_tokens: z.number().int().nonnegative().safe(),
    ai_output_tokens: z.number().int().nonnegative().safe(),
    ai_estimated_cost_centimes: z.number().int().nonnegative().safe(),
  })
  .superRefine((data, context) => {
    const ai = data.ai_proposal;
    if (
      ai.objective !== data.goal ||
      ai.daily_budget_centimes !== data.budget_centimes ||
      ai.creative_id !== data.creative_id ||
      ai.prompt_version !== data.ai_prompt_version ||
      ai.model_version !== data.ai_model_version
    )
      context.addIssue({ code: 'custom', message: 'Inconsistent server proposal' });
  });
export const approvalSchema = z.object({
  approval_id: uuid,
  draft_id: uuid,
  proposal_version: z.number().int().positive().safe(),
  payload_hash: z.string().regex(/^[a-f0-9]{64}$/),
  status: z.enum(['PENDING', 'APPROVED', 'REJECTED', 'CONSUMED']),
  requested_by: uuid,
  requested_at: time,
  expires_at: time,
  decided_by: uuid.nullable(),
  decided_at: time.nullable(),
});
export const executionSchema = z.object({
  execution_id: uuid,
  draft_id: uuid,
  approval_id: uuid,
  status: z.enum(['PENDING', 'EXECUTING', 'PUBLISHED', 'FAILED', 'RECONCILIATION_REQUIRED']),
  requested_at: time,
  updated_at: time,
  external_campaign_id: z.string().nullable(),
  external_ad_set_id: z.string().nullable(),
  external_creative_id: z.string().nullable(),
  external_ad_id: z.string().nullable(),
  external_status: z.string().nullable(),
  failure_code: z.string().nullable(),
});
export type Proposal = z.infer<typeof proposalSchema>;
export type GeneratedProposal = z.infer<typeof generatedSchema>;
export type Approval = z.infer<typeof approvalSchema>;
export type Execution = z.infer<typeof executionSchema>;
export type GenerateInput = z.infer<typeof generateBody>;
export type ManualInput = z.infer<typeof manualBody>;
export function materialMatches(base: Proposal, full: GeneratedProposal) {
  return (
    base.draft_id === full.draft_id &&
    base.product_id === full.product_id &&
    base.creative_id === full.creative_id &&
    base.ad_account_id === full.ad_account_id &&
    base.goal === full.goal &&
    base.budget_centimes === full.budget_centimes &&
    base.instructions === full.instructions
  );
}

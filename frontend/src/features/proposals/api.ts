import { z } from '../../shared/api/validation-policy';
import type { ApiClient } from '../../shared/api/client';
import { ApiError } from '../../shared/api/errors';
import { campaignSchema, uuid } from '../../shared/api/schemas';
import {
  approvalSchema,
  executionSchema,
  generatedSchema,
  generateBody,
  manualBody,
  proposalSchema,
  type GenerateInput,
  type ManualInput,
} from './contracts';
const root = '/api/v1/campaign-proposals';
function id(value: string) {
  return uuid.parse(value);
}
export class ProposalApi {
  constructor(private readonly client: ApiClient) {}
  list(after?: string, signal?: AbortSignal) {
    return this.client.request(`${root}${after ? `?after=${id(after)}` : ''}`, {
      schema: z.array(proposalSchema),
      signal,
    });
  }
  get(draft: string, signal?: AbortSignal) {
    return this.client.request(`${root}/${id(draft)}`, { schema: proposalSchema, signal });
  }
  async generate(input: GenerateInput, key: string, signal?: AbortSignal) {
    const body = generateBody.parse(input);
    const response = await this.client.requestResponse(`${root}/generate`, {
      method: 'POST',
      body,
      idempotencyKey: key,
      schema: generatedSchema,
      signal,
      deadlineMs: 75_000,
    });
    if (
      ![200, 201].includes(response.status) ||
      response.data.product_id !== body.product_id ||
      response.data.creative_id !== body.creative_id ||
      response.data.ad_account_id !== body.ad_account_id
    )
      throw new ApiError('INVALID_RESPONSE', response.status, response.requestId);
    return response.data;
  }
  async manual(input: ManualInput, key: string, signal?: AbortSignal) {
    const response = await this.client.requestResponse(root, {
      method: 'POST',
      body: manualBody.parse(input),
      idempotencyKey: key,
      schema: proposalSchema,
      signal,
    });
    if (![200, 201].includes(response.status))
      throw new ApiError('INVALID_RESPONSE', response.status, response.requestId);
    return response.data;
  }
  async requestApproval(draft: string) {
    const response = await this.client.requestResponse(`${root}/${id(draft)}/approvals`, {
      method: 'POST',
      schema: approvalSchema,
    });
    if (![200, 201].includes(response.status) || response.data.draft_id !== draft)
      throw new ApiError('INVALID_RESPONSE', response.status, response.requestId);
    return response.data;
  }
  async decide(draft: string, approval: string, decision: 'APPROVE' | 'REJECT') {
    const response = await this.client.requestResponse(
      `${root}/${id(draft)}/approvals/${id(approval)}/decision`,
      { method: 'POST', body: { decision }, schema: approvalSchema },
    );
    if (
      response.status !== 200 ||
      response.data.draft_id !== draft ||
      response.data.approval_id !== approval ||
      response.data.status !== (decision === 'APPROVE' ? 'APPROVED' : 'REJECTED')
    )
      throw new ApiError('INVALID_RESPONSE', response.status, response.requestId);
    return response.data;
  }
  async publish(draft: string, key: string, signal?: AbortSignal) {
    const response = await this.client.requestResponse(`${root}/${id(draft)}/publish`, {
      method: 'POST',
      idempotencyKey: key,
      schema: executionSchema,
      signal,
    });
    if (![200, 201, 202].includes(response.status) || response.data.draft_id !== draft)
      throw new ApiError('INVALID_RESPONSE', response.status, response.requestId);
    return response.data;
  }
  campaign(draft: string, signal?: AbortSignal) {
    return this.client.request(`/api/v1/campaigns/${id(draft)}`, {
      schema: campaignSchema,
      signal,
    });
  }
}

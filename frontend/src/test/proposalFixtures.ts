import { http, HttpResponse } from 'msw';
import type {
  Approval,
  Execution,
  GeneratedProposal,
  GenerateInput,
  Proposal,
} from '../features/proposals/contracts';
import { server } from './server';
import { requestId, session, testHost } from './fixtures';
import { createRuntime } from '../app/runtime';
export const draftId = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
export const productId = '66666666-6666-4666-8666-666666666666';
export const creativeId = '77777777-7777-4777-8777-777777777777';
export const input: GenerateInput = {
  product_id: productId,
  creative_id: creativeId,
  ad_account_id: 'act_fixture',
  objective: 'SALES',
  daily_budget_centimes: 7500,
  locations: ['MA'],
  instructions: 'Keep the wording grounded.',
};
export const generated: GeneratedProposal = {
  draft_id: draftId,
  product_id: productId,
  creative_id: creativeId,
  ad_account_id: input.ad_account_id,
  goal: 'TRAFFIC',
  budget_centimes: 9000,
  instructions: input.instructions,
  status: 'DRAFT',
  version: 1,
  created_at: '2026-10-01T12:00:00Z',
  updated_at: '2026-10-01T12:00:00Z',
  ai_proposal: {
    objective: 'TRAFFIC',
    daily_budget_centimes: 9000,
    currency: 'MAD',
    targeting: { locations: ['MA', 'Casablanca'] },
    creative_id: creativeId,
    headline: 'A thoughtful everyday essential.',
    primary_text: 'Discover the details. Choose what works for you.',
    call_to_action: 'LEARN_MORE',
    explanation: 'A discovery-focused concept based on the supplied context.',
    evidence: ['Authorized product context supplied by the fixture.'],
    prompt_version: 'fixture-prompt-v1',
    model_version: 'fixture-model-v1',
  },
  ai_prompt_version: 'fixture-prompt-v1',
  ai_model_version: 'fixture-model-v1',
  ai_input_tokens: 80,
  ai_output_tokens: 40,
  ai_estimated_cost_centimes: 1,
};
export const approval: Approval = {
  approval_id: 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
  draft_id: draftId,
  proposal_version: 1,
  payload_hash: 'a'.repeat(64),
  status: 'PENDING',
  requested_by: session().principalId,
  requested_at: '2026-10-01T12:01:00Z',
  expires_at: '2036-10-01T12:31:00Z',
  decided_by: null,
  decided_at: null,
};
export const execution: Execution = {
  execution_id: 'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
  draft_id: draftId,
  approval_id: approval.approval_id,
  status: 'PUBLISHED',
  requested_at: '2026-10-01T12:02:00Z',
  updated_at: '2026-10-01T12:02:01Z',
  external_campaign_id: 'fixture-campaign',
  external_ad_set_id: 'fixture-adset',
  external_creative_id: 'fixture-creative',
  external_ad_id: 'fixture-ad',
  external_status: 'PAUSED',
  failure_code: null,
};
export function baseOf(full = generated): Proposal {
  const {
    draft_id,
    product_id,
    creative_id,
    ad_account_id,
    goal,
    budget_centimes,
    instructions,
    status,
    version,
    created_at,
    updated_at,
  } = full;
  return {
    draft_id,
    product_id,
    creative_id,
    ad_account_id,
    goal,
    budget_centimes,
    instructions,
    status,
    version,
    created_at,
    updated_at,
  };
}
export const base = 'http://api.local/api/v1/campaign-proposals';
export const headers = { 'X-Request-ID': requestId };
export function apiFailure(code: string, status: number) {
  return HttpResponse.json(
    { error: { code, message: 'Private backend diagnostic', details: [] }, request_id: requestId },
    { status, headers },
  );
}
export function workflow() {
  let draft = baseOf();
  let generatedCount = 0;
  const calls: { path: string; key: string | null; body: string }[] = [];
  const capture = async (request: Request) =>
    calls.push({
      path: new URL(request.url).pathname,
      key: request.headers.get('Idempotency-Key'),
      body: await request.text(),
    });
  server.use(
    http.post(`${base}/generate`, async ({ request }) => {
      await capture(request);
      generatedCount++;
      return HttpResponse.json(
        {
          ...generated,
          draft_id: generatedCount === 1 ? draftId : 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaab',
        },
        { status: 201, headers },
      );
    }),
    http.post(base, async ({ request }) => {
      await capture(request);
      return HttpResponse.json(baseOf(), { status: 201, headers });
    }),
    http.get(base, () => HttpResponse.json([draft])),
    http.get(`${base}/${draftId}`, () => HttpResponse.json(draft)),
    http.post(`${base}/${draftId}/approvals`, async ({ request }) => {
      await capture(request);
      draft = { ...draft, status: 'PENDING_APPROVAL', version: 2 };
      return HttpResponse.json(approval, { status: 201, headers });
    }),
    http.post(
      `${base}/${draftId}/approvals/${approval.approval_id}/decision`,
      async ({ request }) => {
        await capture(request);
        const body = JSON.parse(calls.at(-1)!.body) as { decision: 'APPROVE' | 'REJECT' };
        draft = {
          ...draft,
          status: body.decision === 'APPROVE' ? 'APPROVED' : 'REJECTED',
          version: 3,
        };
        return HttpResponse.json(
          {
            ...approval,
            status: draft.status,
            decided_by: session().principalId,
            decided_at: '2026-10-01T12:02:00Z',
          },
          { headers },
        );
      },
    ),
    http.post(`${base}/${draftId}/publish`, async ({ request }) => {
      await capture(request);
      return HttpResponse.json(execution, { status: 201, headers });
    }),
    http.get(`http://api.local/api/v1/campaigns/${draftId}`, () =>
      HttpResponse.json({
        campaign_id: draftId,
        product_id: productId,
        ad_account_id: input.ad_account_id,
        status: 'PAUSED',
        created_at: generated.created_at,
        updated_at: generated.updated_at,
        external_campaign_id: execution.external_campaign_id,
        external_status: 'PAUSED',
        failure_code: null,
        upstream_state_warning: null,
      }),
    ),
  );
  return {
    calls,
    draft: () => draft,
    change: (patch: Partial<Proposal>) => {
      draft = { ...draft, ...patch };
    },
  };
}
export async function isolatedRuntime(role: 'ads_admin' | 'ads_manager' = 'ads_admin') {
  const host = testHost(session({ roles: [role] }));
  const runtime = createRuntime(host, 'http://api.local', { generation: true, publication: true });
  await runtime.identity.reload();
  return { runtime, host };
}
export function catalogHost() {
  const host = testHost(session({ roles: ['ads_admin'] }));
  host.catalog = {
    approvedMediaOrigins: [],
    listProducts: async () => [
      {
        productId,
        title: 'Authorized fixture product',
        availableUnits: null,
        grossMarginPct: null,
        thumbnailUrl: null,
      },
    ],
    listCreatives: async () => [
      {
        creativeId,
        productId,
        title: 'Authorized fixture creative',
        status: 'APPROVED',
        mediaUrl: null,
      },
    ],
  };
  return host;
}

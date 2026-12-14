import { describe, expect, it } from 'vitest';
import { http, HttpResponse } from 'msw';
import { server } from '../../test/server';
import {
  apiFailure,
  base,
  baseOf,
  draftId,
  execution,
  generated,
  headers,
  input,
  isolatedRuntime,
  workflow,
} from '../../test/proposalFixtures';
import { sellerB, session, testHost } from '../../test/fixtures';
import { createRuntime } from '../../app/runtime';
import { ApiError } from '../../shared/api/errors';
async function approved() {
  const harness = workflow();
  const { runtime, host } = await isolatedRuntime();
  await runtime.proposals.generate(input);
  await runtime.proposals.requestApproval(draftId);
  await runtime.proposals.decide(draftId, 'APPROVE');
  return { harness, runtime, host };
}
describe('proposal actions', () => {
  it('generates directly once with the full body and reconciles server output', async () => {
    const harness = workflow();
    const { runtime } = await isolatedRuntime();
    const [a, b] = await Promise.all([
      runtime.proposals.generate(input),
      runtime.proposals.generate(input),
    ]);
    expect(a).toEqual(b);
    expect(harness.calls).toHaveLength(1);
    expect(harness.calls[0]!.path).toBe('/api/v1/campaign-proposals/generate');
    expect(JSON.parse(harness.calls[0]!.body)).toEqual(input);
    expect(harness.calls[0]!.key).toMatch(/^[a-f0-9-]{36}$/);
    expect(a.budget_centimes).not.toBe(input.daily_budget_centimes);
    expect(a.goal).toBe('TRAFFIC');
    expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.full).toEqual(generated);
  });
  it('manual creation is a separate base-only call, never generation', async () => {
    const harness = workflow();
    const { runtime } = await isolatedRuntime();
    const result = await runtime.proposals.api.manual(
      {
        product_id: input.product_id,
        creative_id: input.creative_id,
        ad_account_id: input.ad_account_id,
        goal: 'SALES',
        budget_centimes: 7500,
        instructions: '',
      },
      crypto.randomUUID(),
    );
    expect(harness.calls.map((call) => call.path)).toEqual(['/api/v1/campaign-proposals']);
    expect(result).not.toHaveProperty('ai_proposal');
    expect(runtime.proposals.getSnapshot().reviews.size).toBe(0);
  });
  it('requires a distinct action before changing input and uses a different key', async () => {
    const harness = workflow();
    const { runtime } = await isolatedRuntime();
    await runtime.proposals.generate(input);
    expect(() =>
      runtime.proposals.generate({ ...input, instructions: 'Different direction' }),
    ).toThrow(ApiError);
    runtime.proposals.newProposal();
    const next = await runtime.proposals.generate({
      ...input,
      instructions: 'Different direction',
    });
    expect(next.draft_id).not.toBe(draftId);
    expect(harness.calls).toHaveLength(2);
    expect(harness.calls[0]!.key).not.toBe(harness.calls[1]!.key);
    expect(harness.draft()).toEqual(baseOf());
  });
  it.each([
    [409, 'STATE_CONFLICT'],
    [422, 'VALIDATION_FAILED'],
    [429, 'RATE_LIMITED'],
  ] as const)(
    'keeps %s admission failures explicit without an automatic retry',
    async (status, code) => {
      let calls = 0;
      workflow();
      server.use(
        http.post(`${base}/generate`, () => {
          calls++;
          return apiFailure(code, status);
        }),
      );
      const { runtime } = await isolatedRuntime();
      await expect(runtime.proposals.generate(input)).rejects.toMatchObject({ status, code });
      await expect(runtime.proposals.generate(input)).rejects.toMatchObject({ status });
      expect(calls).toBe(1);
      expect(runtime.proposals.getSnapshot().generation?.phase).toBe('failed');
    },
  );
  it.each(['currency', 'budget', 'unsafe-number', 'missing-copy'])(
    'rejects malformed AI %s output and preserves uncertainty',
    async (kind) => {
      workflow();
      const broken = structuredClone(generated) as unknown as Record<string, unknown>;
      const ai = broken.ai_proposal as Record<string, unknown>;
      if (kind === 'currency') ai.currency = 'USD';
      if (kind === 'budget') ai.daily_budget_centimes = 123;
      if (kind === 'unsafe-number') broken.ai_input_tokens = Number.MAX_SAFE_INTEGER + 1;
      if (kind === 'missing-copy') delete ai.headline;
      server.use(
        http.post(`${base}/generate`, () => HttpResponse.json(broken, { status: 201, headers })),
      );
      const { runtime } = await isolatedRuntime();
      await expect(runtime.proposals.generate(input)).rejects.toMatchObject({
        code: 'INVALID_RESPONSE',
      });
      expect(runtime.proposals.getSnapshot().generation?.phase).toBe('unknown');
      expect(runtime.proposals.getSnapshot().reviews.size).toBe(0);
    },
  );
  it('keeps deployed paid generation and publication gates closed', async () => {
    workflow();
    const runtime = createRuntime(testHost(), 'http://api.local');
    await runtime.identity.reload();
    expect(() => runtime.proposals.generate(input)).toThrow('AI generation');
    expect(() => runtime.proposals.publish(draftId)).toThrow('Publication');
  });
  it('cannot recover full review from a base GET or a new session', async () => {
    workflow();
    const { runtime } = await isolatedRuntime();
    await runtime.proposals.generate(input);
    const fresh = (await isolatedRuntime()).runtime;
    expect(await fresh.proposals.api.get(draftId)).not.toHaveProperty('ai_proposal');
    await expect(fresh.proposals.requestApproval(draftId)).rejects.toMatchObject({
      code: 'REVIEW_UNAVAILABLE',
    });
    expect(fresh.proposals.getSnapshot().reviews.size).toBe(0);
  });
  it('denies manager decisions even when that manager requested approval', async () => {
    const harness = workflow();
    const { runtime } = await isolatedRuntime('ads_manager');
    await runtime.proposals.generate(input);
    await runtime.proposals.requestApproval(draftId);
    expect(() => runtime.proposals.decide(draftId, 'APPROVE')).toThrow(ApiError);
    expect(harness.calls.some((call) => call.path.endsWith('/decision'))).toBe(false);
  });
  it('accepts documented metadata offsets and permits the same authorized actor', async () => {
    const { harness, runtime } = await approved();
    expect(harness.draft().version).toBe(3);
    expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.approval?.proposal_version).toBe(
      1,
    );
    const request = harness.calls.find((call) => call.path.endsWith('/approvals'));
    expect(request?.body).toBe('');
    expect(request?.key).toBeNull();
    const decision = harness.calls.find((call) => call.path.endsWith('/decision'));
    expect(JSON.parse(decision!.body)).toEqual({ decision: 'APPROVE' });
    expect(decision?.key).toBeNull();
  });
  it('refetches material before deciding and rejects a changed budget', async () => {
    const harness = workflow();
    const { runtime } = await isolatedRuntime();
    await runtime.proposals.generate(input);
    await runtime.proposals.requestApproval(draftId);
    harness.change({ budget_centimes: 10000 });
    await expect(runtime.proposals.decide(draftId, 'APPROVE')).rejects.toMatchObject({
      code: 'REVIEW_CHANGED',
    });
    expect(harness.calls.filter((call) => call.path.endsWith('/decision'))).toHaveLength(0);
  });
  it('submits rejection separately and stores only the server decision', async () => {
    const harness = workflow();
    const { runtime } = await isolatedRuntime();
    await runtime.proposals.generate(input);
    await runtime.proposals.requestApproval(draftId);
    const result = await runtime.proposals.decide(draftId, 'REJECT');
    expect(result.status).toBe('REJECTED');
    expect(harness.draft().status).toBe('REJECTED');
  });
  it('drops identity-A output and in-memory input when identity changes mid-generation', async () => {
    workflow();
    let release!: () => void;
    let started!: () => void;
    const waiting = new Promise<void>((resolve) => {
      started = resolve;
    });
    const paused = new Promise<void>((resolve) => {
      release = resolve;
    });
    server.use(
      http.post(`${base}/generate`, async () => {
        started();
        await paused;
        return HttpResponse.json(generated, { status: 201 });
      }),
    );
    const { runtime, host } = await isolatedRuntime();
    runtime.proposals.setInput({ instructions: 'Seller A private input' });
    const pending = runtime.proposals.generate(input);
    const rejection = expect(pending).rejects.toMatchObject({ code: 'CANCELLED' });
    await waiting;
    host.setSession(session({ sellerId: sellerB }));
    await runtime.identity.reload();
    release();
    await rejection;
    expect(runtime.proposals.getSnapshot().reviews.size).toBe(0);
    expect(runtime.proposals.getSnapshot().input.instructions).toBe('');
    expect(runtime.proposals.getSnapshot().generation).toBeUndefined();
  });
  it('stop waiting does not retry or claim to cancel server generation', async () => {
    workflow();
    let started!: () => void;
    const waiting = new Promise<void>((resolve) => {
      started = resolve;
    });
    server.use(
      http.post(`${base}/generate`, async () => {
        started();
        await new Promise((resolve) => setTimeout(resolve, 20));
        return HttpResponse.json(generated);
      }),
    );
    const { runtime } = await isolatedRuntime();
    const pending = runtime.proposals.generate(input);
    const rejection = expect(pending).rejects.toMatchObject({ code: 'CANCELLED' });
    await waiting;
    runtime.proposals.stopWaiting();
    await rejection;
    expect(runtime.proposals.getSnapshot().generation?.phase).toBe('unknown');
  });
});
describe('publication and observation', () => {
  it('sends one stable key and no body; published-paused stays distinct from activation', async () => {
    const { runtime, harness } = await approved();
    const results = await Promise.all([
      runtime.proposals.publish(draftId),
      runtime.proposals.publish(draftId),
    ]);
    expect(results[0]?.status).toBe('PUBLISHED');
    expect(results[0]?.external_status).toBe('PAUSED');
    expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.publication?.phase).toBe(
      'confirmed',
    );
    const writes = harness.calls.filter((call) => call.path.endsWith('/publish'));
    expect(writes).toHaveLength(1);
    expect(writes[0]?.body).toBe('');
    expect(writes[0]?.key).toBeTruthy();
    expect(harness.calls.some((call) => call.path.endsWith('/resume'))).toBe(false);
  });
  it.each([
    [202, 'EXECUTING'],
    [200, 'RECONCILIATION_REQUIRED'],
  ] as const)('treats HTTP %s / %s as pending', async (status, executionStatus) => {
    const { runtime } = await approved();
    server.use(
      http.post(`${base}/${draftId}/publish`, () =>
        HttpResponse.json({ ...execution, status: executionStatus }, { status }),
      ),
    );
    await runtime.proposals.publish(draftId);
    expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.publication?.phase).toBe(
      'pending',
    );
  });
  it.each(['server-500', 'network-loss', 'malformed-success', 'kill-switch'])(
    'preserves unknown %s outcome without a fresh write or key',
    async (kind) => {
      const { runtime, harness } = await approved();
      let writes = 0;
      server.use(
        http.post(`${base}/${draftId}/publish`, () => {
          writes++;
          harness.change({ status: 'EXECUTING', version: 4 });
          return kind === 'network-loss'
            ? HttpResponse.error()
            : kind === 'malformed-success'
              ? HttpResponse.json({ status: 'PUBLISHED' }, { status: 201 })
              : apiFailure(
                  kind === 'kill-switch' ? 'META_WRITES_DISABLED' : 'INTERNAL_ERROR',
                  kind === 'kill-switch' ? 503 : 500,
                );
        }),
      );
      await expect(runtime.proposals.publish(draftId)).rejects.toBeInstanceOf(ApiError);
      const original = runtime.proposals.getSnapshot().reviews.get(draftId)?.publication;
      await runtime.proposals.observe(draftId);
      await expect(runtime.proposals.publish(draftId)).rejects.toBeInstanceOf(ApiError);
      expect(writes).toBe(1);
      expect(original?.phase).toBe('unknown');
      expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.publication?.reference).toBe(
        original?.reference,
      );
      expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.observedDraft?.status).toBe(
        'EXECUTING',
      );
    },
  );
  it('aborting after a publication request was sent preserves an unknown outcome', async () => {
    const { runtime } = await approved();
    let started!: () => void;
    let calls = 0;
    const sent = new Promise<void>((resolve) => {
      started = resolve;
    });
    server.use(
      http.post(`${base}/${draftId}/publish`, async () => {
        calls++;
        started();
        await new Promise((resolve) => setTimeout(resolve, 20));
        return HttpResponse.json(execution);
      }),
    );
    const pending = runtime.proposals.publish(draftId);
    const rejected = expect(pending).rejects.toMatchObject({ code: 'CANCELLED' });
    await sent;
    runtime.api.abortAll();
    await rejected;
    expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.publication?.phase).toBe(
      'unknown',
    );
    await expect(runtime.proposals.publish(draftId)).rejects.toMatchObject({ code: 'CANCELLED' });
    expect(calls).toBe(1);
  });
  it('cannot supply a new publish key after review memory is lost', async () => {
    const { runtime, harness } = await approved();
    runtime.proposals.clear();
    await expect(runtime.proposals.publish(draftId)).rejects.toMatchObject({
      code: 'REVIEW_UNAVAILABLE',
    });
    expect(harness.calls.filter((call) => call.path.endsWith('/publish'))).toHaveLength(0);
  });
  it('rejects a contradictory execution approval reference after send', async () => {
    const { runtime } = await approved();
    server.use(
      http.post(`${base}/${draftId}/publish`, () =>
        HttpResponse.json({ ...execution, approval_id: draftId }, { status: 201 }),
      ),
    );
    await expect(runtime.proposals.publish(draftId)).rejects.toMatchObject({
      code: 'INVALID_RESPONSE',
    });
    expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.publication?.phase).toBe(
      'unknown',
    );
  });
  it('cannot obtain decision authority from a query-text approval reference', async () => {
    workflow();
    const { runtime } = await isolatedRuntime();
    await runtime.proposals.generate(input);
    await expect(runtime.proposals.decide(draftId, 'APPROVE')).rejects.toMatchObject({
      code: 'REVIEW_UNAVAILABLE',
    });
    expect(runtime.proposals.getSnapshot().reviews.get(draftId)?.approval).toBeUndefined();
  });
});

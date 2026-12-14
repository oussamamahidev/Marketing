import { analysisSchema } from '../recommendations/contracts';
import { it, expect } from 'vitest';
import { http, HttpResponse } from 'msw';
import { createRuntime } from '../../app/runtime';
import { server } from '../../test/server';
import {
  campaignId,
  runId,
  run,
  windowRange,
  campaign,
  monitoringFixture,
  monitoringHost,
} from '../../test/monitoringFixtures';
import { session, testHost, sellerB } from '../../test/fixtures';
import { ApiError } from '../../shared/api/errors';
async function runtime(enabled = true, host = monitoringHost()) {
  const value = createRuntime(
    host,
    'http://api.local',
    { generation: false, publication: false },
    { operations: enabled, analysis: enabled },
  );
  await value.identity.reload();
  return value;
}
it('sends only supported campaign and analytic filters and separates date from UUID cursor', async () => {
  const fixture = monitoringFixture(),
    r = await runtime();
  await r.monitoring.api.campaigns(
    {
      status: 'ACTIVE',
      product_id: campaign.product_id,
      ad_account_id: 'act_fixture',
      created_from: '2026-10-01T00:00:00Z',
    },
    campaignId,
  );
  await r.monitoring.api.analytics(windowRange, runId);
  await r.monitoring.api.daily(campaignId, windowRange, '2026-10-01');
  expect([...fixture.calls[0]!.query.keys()]).toEqual([
    'status',
    'product_id',
    'ad_account_id',
    'created_from',
    'cursor',
  ]);
  expect([...fixture.calls[1]!.query.keys()]).toEqual(['date_start', 'date_end', 'cursor']);
  expect(fixture.calls[2]!.query.get('cursor')).toBe('2026-10-01');
});
it('keeps shipped actions and paid analysis disabled', async () => {
  monitoringFixture();
  const r = await runtime(false);
  expect(() => r.monitoring.action(campaignId, 'RESUME')).toThrow('Campaign changes');
  expect(() => r.monitoring.analyze(campaignId, windowRange)).toThrow('Paid diagnosis');
});
it('deduplicates confirmed bodyless pause/resume and only reports actual returned state', async () => {
  const fixture = monitoringFixture(),
    r = await runtime();
  const [a, b] = await Promise.all([
    r.monitoring.action(campaignId, 'PAUSE'),
    r.monitoring.action(campaignId, 'PAUSE'),
  ]);
  expect(a).toEqual(b);
  expect(a.campaign.status).toBe('PAUSED');
  await r.monitoring.action(campaignId, 'RESUME');
  const writes = fixture.calls.filter(
    (c) => c.path.endsWith('/pause') || c.path.endsWith('/resume'),
  );
  expect(writes).toHaveLength(2);
  expect(writes.every((c) => c.body === '' && !!c.key)).toBe(true);
  expect(writes[0]!.key).not.toBe(writes[1]!.key);
});
it('accepts a no-change 200 only with confirmed local and external status', async () => {
  monitoringFixture();
  const r = await runtime();
  server.use(
    http.post(`http://api.local/api/v1/campaigns/${campaignId}/pause`, () =>
      HttpResponse.json({
        action: 'PAUSE',
        changed: false,
        campaign: { ...campaign, status: 'PAUSED', external_status: 'PAUSED' },
      }),
    ),
  );
  const result = await r.monitoring.action(campaignId, 'PAUSE');
  expect(result.changed).toBe(false);
  expect(r.monitoring.getSnapshot().actions.get(campaignId)?.phase).toBe('confirmed');
});
it('keeps 202/reconciliation required despite a matching external PAUSED status', async () => {
  const fixture = monitoringFixture(),
    r = await runtime();
  server.use(
    http.post(`http://api.local/api/v1/campaigns/${campaignId}/pause`, () => {
      fixture.change({
        status: 'RECONCILIATION_REQUIRED',
        external_status: 'PAUSED',
        upstream_state_warning: 'UPSTREAM_STATE_UNCERTAIN',
      });
      return HttpResponse.json(
        {
          action: 'PAUSE',
          changed: false,
          campaign: {
            ...campaign,
            status: 'RECONCILIATION_REQUIRED',
            external_status: 'PAUSED',
            upstream_state_warning: 'UPSTREAM_STATE_UNCERTAIN',
          },
        },
        { status: 202 },
      );
    }),
  );
  await r.monitoring.action(campaignId, 'PAUSE');
  await r.monitoring.observe(campaignId);
  expect(r.monitoring.getSnapshot().actions.get(campaignId)?.phase).toBe('pending');
  expect(() => r.monitoring.action(campaignId, 'RESUME')).toThrow();
});
it.each(['500', 'network', 'invalid'])(
  'blocks new writes after ambiguous %s despite available reads',
  async (kind) => {
    monitoringFixture();
    const r = await runtime();
    let writes = 0;
    server.use(
      http.post(`http://api.local/api/v1/campaigns/${campaignId}/pause`, () => {
        writes++;
        return kind === 'network'
          ? HttpResponse.error()
          : kind === 'invalid'
            ? HttpResponse.json({ changed: true })
            : HttpResponse.json({}, { status: 500 });
      }),
    );
    await expect(r.monitoring.action(campaignId, 'PAUSE')).rejects.toBeInstanceOf(ApiError);
    await r.monitoring.observe(campaignId);
    expect(r.monitoring.getSnapshot().actions.get(campaignId)?.phase).toBe('unknown');
    await expect(r.monitoring.action(campaignId, 'PAUSE')).rejects.toBeInstanceOf(ApiError);
    expect(() => r.monitoring.action(campaignId, 'RESUME')).toThrow();
    expect(writes).toBe(1);
  },
);
it('rejects operation permission without a provider write', async () => {
  const f = monitoringFixture(),
    r = await runtime(true, testHost(session({ roles: ['ads_viewer'] })));
  expect(() => r.monitoring.action(campaignId, 'RESUME')).toThrow();
  expect(() => r.monitoring.analyze(campaignId, windowRange)).toThrow();
  expect(f.calls).toHaveLength(0);
});
it('uses one metered analysis key per immutable period and a distinct explicit period action', async () => {
  const f = monitoringFixture(),
    r = await runtime();
  await Promise.all([
    r.monitoring.analyze(campaignId, windowRange),
    r.monitoring.analyze(campaignId, windowRange),
  ]);
  await r.monitoring.analyze(campaignId, { ...windowRange, date_start: '2026-10-02' });
  const writes = f.calls.filter((c) => c.path.endsWith('/analyze'));
  expect(writes).toHaveLength(2);
  expect(JSON.parse(writes[0]!.body)).toEqual(windowRange);
  expect(writes[0]!.key).not.toBe(writes[1]!.key);
  expect(run.executable).toBe(false);
});
it.each([201, 200, 202])(
  'interprets analysis HTTP %s without a status endpoint',
  async (status) => {
    monitoringFixture();
    const r = await runtime();
    server.use(
      http.post(`http://api.local/api/v1/campaigns/${campaignId}/analyze`, () =>
        HttpResponse.json(
          {
            ...run,
            status: status === 202 ? 'RUNNING' : 'COMPLETED',
            diagnosis: status === 202 ? null : run.diagnosis,
          },
          { status },
        ),
      ),
    );
    const result = await r.monitoring.analyze(campaignId, windowRange);
    expect(result.status).toBe(status === 202 ? 'RUNNING' : 'COMPLETED');
  },
);
it.each([403, 429, 503])(
  'shows analysis admission/dependency HTTP %s without retry',
  async (status) => {
    monitoringFixture();
    const r = await runtime();
    let calls = 0;
    server.use(
      http.post(`http://api.local/api/v1/campaigns/${campaignId}/analyze`, () => {
        calls++;
        return HttpResponse.json(
          {
            error: {
              code:
                status === 403
                  ? 'FORBIDDEN'
                  : status === 429
                    ? 'AI_BUDGET_EXCEEDED'
                    : 'DEPENDENCY_UNAVAILABLE',
              message: 'Fixture',
              details: [],
            },
            request_id: runId,
          },
          { status },
        );
      }),
    );
    await expect(r.monitoring.analyze(campaignId, windowRange)).rejects.toMatchObject({ status });
    await expect(r.monitoring.analyze(campaignId, windowRange)).rejects.toMatchObject({ status });
    expect(calls).toBe(1);
  },
);
it('rejects executable or incomplete AI output', async () => {
  monitoringFixture();
  const r = await runtime();
  server.use(
    http.post(`http://api.local/api/v1/campaigns/${campaignId}/analyze`, () =>
      HttpResponse.json({ ...run, executable: true }),
    ),
  );
  await expect(r.monitoring.analyze(campaignId, windowRange)).rejects.toMatchObject({
    code: 'INVALID_RESPONSE',
  });
});
it('clears operations and aborts former seller reads when identity changes', async () => {
  monitoringFixture();
  const host = monitoringHost(),
    r = await runtime(true, host);
  server.use(
    http.get(`http://api.local/api/v1/analytics/campaigns/${campaignId}`, async () => {
      await new Promise((resolve) => setTimeout(resolve, 40));
      return HttpResponse.json({});
    }),
  );
  const pending = r.monitoring.api.summary(campaignId, windowRange);
  const rejected = expect(pending).rejects.toBeInstanceOf(ApiError);
  host.setSession(session({ sellerId: sellerB }));
  await r.identity.reload();
  await rejected;
  expect(r.monitoring.getSnapshot().analyses.size).toBe(0);
  expect(r.monitoring.getSnapshot().actions.size).toBe(0);
});

it.each(['RUNNING', 'FAILED'])(
  'rejects a contradictory %s diagnosis while retaining valid null results',
  (status) => {
    expect(analysisSchema.safeParse({ ...run, status, diagnosis: null }).success).toBe(true);
    expect(analysisSchema.safeParse({ ...run, status }).success).toBe(false);
  },
);
it('rejects a completed run without its validated diagnosis', () => {
  expect(analysisSchema.safeParse({ ...run, diagnosis: null }).success).toBe(false);
});

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { App } from '../../app/App';
import { createRuntime } from '../../app/runtime';
import { server } from '../../test/server';
import { campaign, campaignId } from '../../test/monitoringData';
import { session, testHost } from '../../test/fixtures';
import { bodies, operationId, stream, thread, threadId } from '../../test/assistantData';
import type { Intent } from './contracts';
function mount(
  path = `/assistant/${threadId}?campaign_id=${campaignId}`,
  ready = false,
  host = testHost(),
) {
  window.history.replaceState({}, '', path);
  const calls: { path: string; body: unknown; key: string | null }[] = [];
  let messages: {
    message_id: string;
    operation_id: string;
    role: string;
    text: string;
    created_at: string;
  }[] = [];
  server.use(
    http.get('http://api.local/api/v1/campaigns', () =>
      HttpResponse.json({ items: [campaign], next_cursor: null }),
    ),
    http.get(`http://api.local/api/v1/campaigns/${campaignId}`, () => HttpResponse.json(campaign)),
    http.post('http://api.local/api/v1/assistant/threads', ({ request }) => {
      calls.push({ path: new URL(request.url).pathname, body: request.body, key: null });
      return HttpResponse.json(thread, { status: 201 });
    }),
    http.get(`http://api.local/api/v1/assistant/threads/${threadId}`, () =>
      HttpResponse.json({ thread, messages }),
    ),
    http.post(
      `http://api.local/api/v1/assistant/threads/${threadId}/messages`,
      async ({ request }) => {
        const body = (await request.json()) as { intent: Intent; text: string };
        calls.push({
          path: new URL(request.url).pathname,
          body,
          key: request.headers.get('Idempotency-Key'),
        });
        messages = [
          {
            message_id: operationId,
            operation_id: operationId,
            role: 'assistant',
            text: '<img src=x onerror=alert(1)> safe fixture text',
            created_at: thread.created_at,
          },
        ];
        return new HttpResponse(stream(body.intent, messages[0]!.text), {
          headers: { 'Content-Type': 'text/event-stream', 'X-Assistant-Operation-ID': operationId },
        });
      },
    ),
  );
  const runtime = createRuntime(host, 'http://api.local', {
    generation: ready,
    publication: false,
  });
  render(<App runtime={runtime} />);
  return { runtime, calls, host };
}
it('loads a known thread and escapes XSS text in the saved transcript/result', async () => {
  const { calls } = mount();
  const user = userEvent.setup();
  await user.type(await screen.findByLabelText('Your request'), 'Explain saved state');
  await waitFor(() =>
    expect(screen.getByRole('button', { name: /Send focused request/ })).toBeEnabled(),
  );
  await user.click(screen.getByRole('button', { name: /Send focused request/ }));
  expect(await screen.findByRole('heading', { name: 'Operation completed' })).toBeInTheDocument();
  expect(
    await screen.findByText('<img src=x onerror=alert(1)> safe fixture text'),
  ).toBeInTheDocument();
  expect(document.querySelector('img[src="x"]')).toBeNull();
  expect(calls).toHaveLength(1);
  expect(calls[0]?.key).toBeTruthy();
  expect(calls[0]?.body).toEqual({ ...bodies.explain_campaign, text: 'Explain saved state' });
  expect(screen.getByRole('link', { name: /Open campaign/ })).toHaveAttribute(
    'href',
    `/campaigns/${campaignId}`,
  );
});
it('sends metrics with a UTC half-open period and no unrelated proposal fields', async () => {
  const { calls } = mount(
    `/assistant/${threadId}?campaign_id=${campaignId}&from=2026-10-01&through=2026-10-03`,
  );
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: /Inspect metrics/ }));
  await user.type(screen.getByLabelText('Your request'), 'Inspect saved metrics');
  await waitFor(() =>
    expect(screen.getByRole('button', { name: /Send focused request/ })).toBeEnabled(),
  );
  await user.click(screen.getByRole('button', { name: /Send focused request/ }));
  expect(await screen.findByRole('heading', { name: 'Persisted evidence' })).toBeInTheDocument();
  expect(calls[0]?.body).toEqual(bodies.inspect_metrics);
  expect(screen.getByText('10%', { exact: true })).toBeInTheDocument();
});
it('links saved advisory summaries to the known campaign, never an invented run/apply action', async () => {
  const { calls } = mount();
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: /View recommendations/ }));
  await user.type(screen.getByLabelText('Your request'), 'Read saved advice');
  await waitFor(() =>
    expect(screen.getByRole('button', { name: /Send focused request/ })).toBeEnabled(),
  );
  await user.click(screen.getByRole('button', { name: /Send focused request/ }));
  expect(await screen.findByRole('link', { name: /Open full campaign advice/ })).toHaveAttribute(
    'href',
    `/campaigns/${campaignId}`,
  );
  expect(calls[0]?.body).toEqual(bodies.list_recommendations);
  expect(screen.queryByRole('button', { name: /Apply|Publish|Approve/ })).not.toBeInTheDocument();
});
it('builds a proposal from authorized selectors without filling full-review readiness', async () => {
  const host = testHost();
  host.catalog = {
    approvedMediaOrigins: [],
    listProducts: async () => [
      {
        productId: campaign.product_id,
        title: 'Authorized fixture product',
        availableUnits: null,
        grossMarginPct: null,
        thumbnailUrl: null,
      },
    ],
    listCreatives: async () => [
      {
        creativeId: bodies.start_proposal.proposal.creative_id,
        productId: campaign.product_id,
        title: 'Authorized fixture creative',
        mediaUrl: null,
        status: 'APPROVED',
      },
    ],
  };
  const { calls, runtime } = mount(undefined, true, host);
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: /Draft a proposal/ }));
  await user.selectOptions(
    await screen.findByLabelText('Proposal advertising account'),
    'act_fixture',
  );
  await user.click(await screen.findByRole('button', { name: /Authorized fixture product/ }));
  await user.click(await screen.findByRole('button', { name: 'Choose creative' }));
  await user.type(screen.getByLabelText('Proposal daily budget (MAD)'), '75');
  await user.type(
    screen.getByLabelText('Seller instructions for this proposal'),
    'Use authorized facts',
  );
  await user.click(screen.getByRole('button', { name: /Send focused request/ }));
  expect(await screen.findByRole('link', { name: 'Open proposal review' })).toBeInTheDocument();
  expect(calls[0]?.body).toEqual(bodies.start_proposal);
  expect(runtime.proposals.getSnapshot().reviews.size).toBe(0);
  expect(runtime.proposals.readiness.publication).toBe(false);
  expect(calls.some((call) => /approve|publish|pause|resume/.test(call.path))).toBe(false);
});
it('keeps viewer proposal permission and production generation gates explicit', async () => {
  const { calls } = mount(undefined, false, testHost(session({ roles: ['ads_viewer'] })));
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: /Draft a proposal/ }));
  expect(screen.getByText('Proposal generation requires manager access')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Send focused request/ })).toBeDisabled();
  expect(calls).toHaveLength(0);
});
it('shows an expired/unavailable deep link without fetching invented history endpoints', async () => {
  mount();
  server.use(
    http.get(`http://api.local/api/v1/assistant/threads/${threadId}`, () =>
      HttpResponse.json(
        {
          error: { code: 'RESOURCE_NOT_FOUND', message: 'Unavailable', details: [] },
          request_id: '55555555-5555-4555-8555-555555555555',
        },
        { status: 404 },
      ),
    ),
  );
  expect(
    await screen.findByRole('heading', { name: 'This thread is unavailable' }),
  ).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Send focused request/ })).toBeDisabled();
});
it('clears local recents and visible history when identity changes', async () => {
  const { host } = mount();
  await screen.findByRole('heading', { name: 'Thread dddddddd' });
  expect(screen.getByRole('link', { name: 'Thread dddddddd' })).toBeInTheDocument();
  host.setSession(null);
  await waitFor(() =>
    expect(screen.queryByRole('link', { name: 'Thread dddddddd' })).not.toBeInTheDocument(),
  );
  expect(
    screen.queryByText('<img src=x onerror=alert(1)> safe fixture text'),
  ).not.toBeInTheDocument();
});

it('reads a saved operation after reload without guessing a missing recommendation campaign context', async () => {
  mount();
  server.use(
    http.get(`http://api.local/api/v1/assistant/threads/${threadId}`, () =>
      HttpResponse.json({
        thread,
        messages: [
          {
            message_id: operationId,
            operation_id: operationId,
            role: 'user',
            text: 'Earlier saved advice request',
            created_at: thread.created_at,
          },
        ],
      }),
    ),
    http.get(
      `http://api.local/api/v1/assistant/threads/${threadId}/operations/${operationId}`,
      () =>
        HttpResponse.json({
          operation_id: operationId,
          thread_id: threadId,
          intent: 'list_recommendations',
          status: 'COMPLETED',
          result: {
            event: 'recommendation_ready',
            display: 'Saved summaries',
            data: { items: [], next_cursor: null },
            executable: false,
            approval_required: false,
          },
          failure_code: null,
          cost_allowance_centimes: 0,
        }),
    ),
  );
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Inspect saved operation' }));
  expect(
    await screen.findByRole('heading', { name: 'Saved advisory run summaries' }),
  ).toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'Open full campaign advice' })).not.toBeInTheDocument();
});

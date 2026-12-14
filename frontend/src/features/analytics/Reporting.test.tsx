import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { it, expect } from 'vitest';
import { http, HttpResponse } from 'msw';
import { App } from '../../app/App';
import { createRuntime } from '../../app/runtime';
import { server } from '../../test/server';
import {
  campaignId,
  productId,
  secondId,
  report,
  daily,
  run,
  runId,
  monitoringFixture,
  monitoringHost,
} from '../../test/monitoringFixtures';
import { session, sellerB } from '../../test/fixtures';
const period = 'from=2026-10-01&through=2026-10-03';
function mount(path: string, enabled = false, host = monitoringHost()) {
  window.history.replaceState({}, '', path);
  const runtime = createRuntime(
    host,
    'http://api.local',
    { generation: false, publication: false },
    { operations: enabled, analysis: enabled },
  );
  render(<App runtime={runtime} />);
  return runtime;
}
it('persists supported filter state and removes the cursor when a filter changes', async () => {
  monitoringFixture();
  const urls: URL[] = [];
  server.use(
    http.get('http://api.local/api/v1/campaigns', ({ request }) => {
      urls.push(new URL(request.url));
      return HttpResponse.json({ items: [], next_cursor: secondId });
    }),
  );
  mount(`/campaigns?status=ACTIVE&cursor=${campaignId}&product_id=${productId}`);
  const user = userEvent.setup();
  await screen.findByText('No campaigns in this view');
  await user.selectOptions(screen.getByLabelText('Business status'), 'PAUSED');
  await waitFor(() => expect(urls.at(-1)?.searchParams.get('status')).toBe('PAUSED'));
  expect(urls.at(-1)?.searchParams.has('cursor')).toBe(false);
  expect(new URLSearchParams(window.location.search).get('status')).toBe('PAUSED');
  expect(urls.some((url) => url.searchParams.has('q'))).toBe(false);
});
it('presents truthful units, already-percent values, estimates and historic provenance', async () => {
  monitoringFixture();
  mount(`/analytics/${campaignId}?${period}`);
  await screen.findByText('Delivery, with its context.');
  expect(screen.getAllByRole('heading', { name: 'Estimated contribution' }).length).toBeGreaterThan(
    0,
  );
  expect(screen.getByText('10%')).toBeInTheDocument();
  expect(screen.getByText('MAD 20.00333333 / delivered order')).toBeInTheDocument();
  expect(screen.getByText('insufficient data')).toBeInTheDocument();
  expect(screen.getByText('missing cogs')).toBeInTheDocument();
  expect(screen.getAllByText('zero ad spend').length).toBeGreaterThan(0);
  expect(screen.getByText(report.performance_observed_at!)).toBeInTheDocument();
  expect(screen.getByText('Reporting periods are not aligned')).toBeInTheDocument();
  expect(screen.queryByText(/accounting net profit:/i)).not.toBeInTheDocument();
  expect(screen.getAllByText(/0\.00/).length).toBeGreaterThan(0);
});
it('uses a date cursor for daily pages and resets it on period change', async () => {
  monitoringFixture();
  const requests: URL[] = [];
  server.use(
    http.get(`http://api.local/api/v1/analytics/campaigns/${campaignId}/daily`, ({ request }) => {
      const url = new URL(request.url);
      requests.push(url);
      return HttpResponse.json({
        items: url.searchParams.has('cursor') ? [daily[2]] : daily.slice(0, 2),
        next_cursor: url.searchParams.has('cursor') ? null : '2026-10-02',
      });
    }),
  );
  mount(`/analytics/${campaignId}?${period}`);
  const user = userEvent.setup();
  await screen.findByRole('table', { name: /Daily observations/ });
  await user.click(
    within(screen.getByRole('navigation', { name: 'Daily date pages' })).getByRole('button', {
      name: 'Next',
    }),
  );
  await waitFor(() => expect(requests.at(-1)?.searchParams.get('cursor')).toBe('2026-10-02'));
  await user.clear(screen.getByLabelText('Through date (UTC, inclusive)'));
  await user.type(screen.getByLabelText('Through date (UTC, inclusive)'), '2026-10-05');
  await waitFor(() =>
    expect(new URLSearchParams(window.location.search).has('day_cursor')).toBe(false),
  );
});
it('does not issue an analytics request for an invalid period', async () => {
  const f = monitoringFixture();
  mount('/analytics?from=2026-10-03&through=2026-10-01');
  await screen.findByText('Invalid reporting period');
  expect(f.calls.some((call) => call.path.startsWith('/api/v1/analytics'))).toBe(false);
});
it('labels collection values as campaign rows and never a page-derived seller total', async () => {
  monitoringFixture();
  mount(`/analytics?${period}`);
  await screen.findByRole('table', { name: /Current campaign report page/ });
  expect(screen.getByText('1 shown · no aggregate totals')).toBeInTheDocument();
  expect(screen.queryByText(/all campaigns|seller total/i)).not.toBeInTheDocument();
});
it('keeps live controls disabled and saved advice strictly advisory', async () => {
  const f = monitoringFixture();
  mount(`/campaigns/${campaignId}?${period}`);
  await screen.findByText('Evidence, before advice.');
  expect(screen.getByRole('button', { name: 'Pause campaign' })).toBeDisabled();
  expect(screen.getByRole('button', { name: 'Resume campaign' })).toBeDisabled();
  expect(screen.getByRole('button', { name: 'Request analysis' })).toBeDisabled();
  expect(screen.queryByRole('button', { name: /Apply/ })).not.toBeInTheDocument();
  expect(screen.getByText(/executable: false/)).toBeInTheDocument();
  expect(f.calls.some((c) => c.path.endsWith('/analyze'))).toBe(false);
});
it('shows a RUNNING result absent from the visible page without a made-up status URL', async () => {
  const f = monitoringFixture();
  server.use(
    http.post(`http://api.local/api/v1/campaigns/${campaignId}/analyze`, () =>
      HttpResponse.json({ ...run, status: 'RUNNING', diagnosis: null }, { status: 202 }),
    ),
    http.get(`http://api.local/api/v1/campaigns/${campaignId}/recommendations`, () =>
      HttpResponse.json({ items: [], next_cursor: null }),
    ),
  );
  mount(`/campaigns/${campaignId}?${period}`, true);
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Request analysis' }));
  await user.click(screen.getByRole('button', { name: 'Confirm analysis' }));
  await screen.findByText('Run not present in this page');
  expect(screen.getByText('Analysis is running')).toBeInTheDocument();
  expect(f.calls.some((c) => c.path.includes(`/runs/${runId}`))).toBe(false);
  expect(screen.getByRole('button', { name: 'Request analysis' })).toBeDisabled();
});
it('maps a real 403 report response to safe access guidance', async () => {
  monitoringFixture();
  server.use(
    http.get(`http://api.local/api/v1/analytics/campaigns/${campaignId}`, () =>
      HttpResponse.json(
        { error: { code: 'FORBIDDEN', message: 'Fixture', details: [] }, request_id: runId },
        { status: 403 },
      ),
    ),
  );
  mount(`/analytics/${campaignId}?${period}`);
  await screen.findByText('You do not have permission to access this resource.');
});
it('does not install a former seller report after identity changes', async () => {
  monitoringFixture();
  server.use(
    http.get(`http://api.local/api/v1/analytics/campaigns/${campaignId}`, async ({ request }) => {
      const previous = request.headers.get('Authorization')?.includes('22222222');
      await new Promise((resolve) => setTimeout(resolve, previous ? 80 : 0));
      return HttpResponse.json({ ...report, spend_centimes: previous ? 9999900 : 0 });
    }),
  );
  const host = monitoringHost();
  const runtime = mount(`/analytics/${campaignId}?${period}`, false, host);
  await act(async () => {
    host.setSession(session({ sellerId: sellerB }));
    await runtime.identity.reload();
  });
  await screen.findByText('Delivery, with its context.');
  expect(screen.queryByText(/99,999/)).not.toBeInTheDocument();
});

it.each(['INSUFFICIENT_DATA', 'FAILED'])(
  'distinguishes %s from completed advisory results',
  async (status) => {
    monitoringFixture();
    const diagnosis =
      status === 'FAILED'
        ? null
        : {
            ...run.diagnosis!,
            status: 'INSUFFICIENT_DATA',
            signal: 'INSUFFICIENT_DATA',
            summary: 'There is insufficient measured campaign evidence.',
            likely_causes: [],
            recommendations: [],
            confidence: 'LOW',
          };
    server.use(
      http.get(`http://api.local/api/v1/campaigns/${campaignId}/recommendations`, () =>
        HttpResponse.json({ items: [{ ...run, status, diagnosis }], next_cursor: null }),
      ),
    );
    mount(`/campaigns/${campaignId}?${period}`);
    await screen.findByRole('heading', {
      name: status === 'FAILED' ? 'Analysis failed' : 'Insufficient evidence for a diagnosis',
    });
    expect(
      screen.queryByRole('heading', { name: 'Evidence, before advice.' }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Apply/ })).not.toBeInTheDocument();
  },
);

it.each(['collection', 'daily'])(
  'recovers an invalid %s cursor through an explicit first-page action',
  async (kind) => {
    const f = monitoringFixture();
    mount(
      kind === 'collection'
        ? `/analytics?${period}&cursor=not-a-uuid`
        : `/analytics/${campaignId}?${period}&day_cursor=${runId}`,
    );
    const user = userEvent.setup();
    await user.click(
      await screen.findByRole('button', {
        name: kind === 'collection' ? 'First report page' : 'First daily page',
      }),
    );
    await waitFor(() =>
      expect(
        f.calls.some((call) =>
          kind === 'collection'
            ? call.path === '/api/v1/analytics/campaigns'
            : call.path.endsWith('/daily'),
        ),
      ).toBe(true),
    );
    expect(
      new URLSearchParams(window.location.search).has(
        kind === 'collection' ? 'cursor' : 'day_cursor',
      ),
    ).toBe(false);
  },
);

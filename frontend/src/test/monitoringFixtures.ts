import { campaignId, campaign, report, daily, run } from './monitoringData';
export * from './monitoringData';
// Isolated renderer/API fixtures only; never imported by the production entry.
import { http, HttpResponse } from 'msw';
import { server } from './server';
import { catalogHost } from './proposalFixtures';
import type { Campaign } from '../shared/api/schemas';
export function monitoringHost() {
  return catalogHost();
}
export interface Call {
  path: string;
  query: URLSearchParams;
  key: string | null;
  body: string;
}
export function monitoringFixture() {
  const calls: Call[] = [];
  let current = { ...campaign };
  const capture = async (request: Request) => {
    const url = new URL(request.url);
    calls.push({
      path: url.pathname,
      query: url.searchParams,
      key: request.headers.get('Idempotency-Key'),
      body: await request.text(),
    });
    return url;
  };
  server.use(
    http.get('http://api.local/api/v1/campaigns', async ({ request }) => {
      await capture(request);
      return HttpResponse.json({ items: [current], next_cursor: null });
    }),
    http.get(`http://api.local/api/v1/campaigns/${campaignId}`, async ({ request }) => {
      await capture(request);
      return HttpResponse.json(current);
    }),
    http.post(
      `http://api.local/api/v1/campaigns/${campaignId}/:action`,
      async ({ request, params }) => {
        await capture(request);
        if (params.action === 'analyze') return HttpResponse.json(run, { status: 201 });
        const action = params.action === 'pause' ? 'PAUSE' : 'RESUME';
        current = {
          ...current,
          status: action === 'PAUSE' ? 'PAUSED' : 'ACTIVE',
          external_status: action === 'PAUSE' ? 'PAUSED' : 'ACTIVE',
        };
        return HttpResponse.json({ action, changed: true, campaign: current });
      },
    ),
    http.get('http://api.local/api/v1/analytics/campaigns', async ({ request }) => {
      const url = await capture(request);
      return HttpResponse.json({
        items: [
          {
            ...report,
            date_start: url.searchParams.get('date_start'),
            date_end: url.searchParams.get('date_end'),
          },
        ],
        next_cursor: null,
      });
    }),
    http.get(`http://api.local/api/v1/analytics/campaigns/${campaignId}`, async ({ request }) => {
      const url = await capture(request);
      return HttpResponse.json({
        ...report,
        date_start: url.searchParams.get('date_start'),
        date_end: url.searchParams.get('date_end'),
      });
    }),
    http.get(
      `http://api.local/api/v1/analytics/campaigns/${campaignId}/daily`,
      async ({ request }) => {
        await capture(request);
        return HttpResponse.json({ items: daily, next_cursor: null });
      },
    ),
    http.get(
      `http://api.local/api/v1/campaigns/${campaignId}/recommendations`,
      async ({ request }) => {
        await capture(request);
        return HttpResponse.json({ items: [run], next_cursor: null });
      },
    ),
  );
  return {
    calls,
    change(patch: Partial<Campaign>) {
      current = { ...current, ...patch };
    },
  };
}

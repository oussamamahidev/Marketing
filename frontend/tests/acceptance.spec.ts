import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { writeFileSync, mkdirSync } from 'node:fs';
import { campaign, campaignId, report, daily, run } from '../src/test/monitoringData';
import {
  thread,
  threadId,
  operationId,
  notification,
  receipt,
  stream,
} from '../src/test/assistantData';
const supportId = '55555555-5555-4555-8555-555555555555';
const baseProposal = {
  draft_id: campaignId,
  product_id: campaign.product_id,
  creative_id: '77777777-7777-4777-8777-777777777777',
  ad_account_id: 'act_fixture',
  goal: 'SALES',
  budget_centimes: 7500,
  instructions: 'SIMULATED acceptance input. Not a real campaign.',
  status: 'DRAFT',
  version: 1,
  created_at: '2026-10-01T00:00:00Z',
  updated_at: '2026-10-01T00:00:00Z',
};
const longName =
  'SIMULATED · Casablanca cooperative, artisan products and deliberately long operational account labels';
async function host(page: Page) {
  await page.addInitScript(
    ({ longName }) => {
      let seller = '22222222-2222-4222-8222-222222222222';
      const listeners = new Set<() => void>();
      window.marocAffiliateHost = {
        version: 1,
        getSession: async () => ({
          sellerId: seller,
          principalId: '11111111-1111-4111-8111-111111111111',
          roles: ['ads_admin'],
          permissions: [],
          isPlatformAdmin: true,
          displayName: longName,
        }),
        getAccessToken: async () => `acceptance-fixture-${seller}`,
        subscribe: (fn) => {
          listeners.add(fn);
          return () => {
            listeners.delete(fn);
          };
        },
      };
      window.addEventListener('acceptance:seller', () => {
        seller = '33333333-3333-4333-8333-333333333333';
        for (const fn of listeners) fn();
      });
    },
    { longName },
  );
}
async function fixtures(page: Page) {
  const calls: { method: string; path: string }[] = [];
  await page.route('**/meta/connections**', (route) =>
    route.fulfill({
      json: new URL(route.request().url()).pathname.endsWith('/ad-accounts')
        ? [{ external_account_id: 'act_fixture', name: longName, currency: 'USD', is_active: true }]
        : [],
    }),
  );
  await page.route('**/api/v1/**', (route) => {
    const request = route.request(),
      url = new URL(request.url()),
      path = url.pathname;
    calls.push({ method: request.method(), path });
    const rows = { items: [], next_cursor: null };
    if (request.headers()['authorization']?.includes('33333333')) {
      if (path === '/api/v1/campaigns' || path === '/api/v1/notifications')
        return route.fulfill({ json: rows });
      return route.fulfill({
        status: 404,
        json: {
          error: { code: 'RESOURCE_NOT_FOUND', message: 'Hidden fixture diagnostic', details: [] },
          request_id: supportId,
        },
      });
    }
    if (path === '/api/v1/campaigns')
      return route.fulfill({ json: { ...rows, items: [campaign] } });
    if (path === `/api/v1/campaigns/${campaignId}`) return route.fulfill({ json: campaign });
    if (path.endsWith('/recommendations'))
      return route.fulfill({ json: { ...rows, items: [run] } });
    if (path === '/api/v1/campaign-proposals') return route.fulfill({ json: [baseProposal] });
    if (path === `/api/v1/campaign-proposals/${campaignId}`)
      return route.fulfill({ json: baseProposal });
    if (path === '/api/v1/analytics/campaigns')
      return route.fulfill({
        json: {
          ...rows,
          items: [
            {
              ...report,
              date_start: url.searchParams.get('date_start'),
              date_end: url.searchParams.get('date_end'),
            },
          ],
        },
      });
    if (path.endsWith('/daily')) return route.fulfill({ json: { ...rows, items: daily } });
    if (path === `/api/v1/analytics/campaigns/${campaignId}`)
      return route.fulfill({
        json: {
          ...report,
          date_start: url.searchParams.get('date_start'),
          date_end: url.searchParams.get('date_end'),
        },
      });
    if (path === `/api/v1/assistant/threads/${threadId}`)
      return route.fulfill({ json: { thread, messages: [] } });
    if (path.includes('/operations/')) return route.fulfill({ json: receipt('explain_campaign') });
    if (path === '/api/v1/notifications')
      return route.fulfill({
        json: {
          ...rows,
          items: [
            {
              ...notification,
              message:
                longName +
                ' · Saved notification message; no action is automatically acknowledged.',
            },
          ],
        },
      });
    if (path === '/api/v1/admin/meta-write-control')
      return route.fulfill({
        json: { disabled: true, version: 1, updated_at: '2026-10-12T00:00:00Z' },
      });
    return route.fulfill({
      status: 404,
      json: {
        error: { code: 'RESOURCE_NOT_FOUND', message: 'Hidden fixture diagnostic', details: [] },
        request_id: supportId,
      },
    });
  });
  return calls;
}
const routes = [
  '/dashboard',
  '/settings',
  '/connections',
  '/campaigns',
  '/campaigns/new',
  `/campaigns/${campaignId}`,
  '/proposals',
  `/proposals/${campaignId}`,
  `/proposals/${campaignId}/approval`,
  `/proposals/${campaignId}/publication`,
  '/analytics',
  `/analytics/${campaignId}?from=2026-10-01&through=2026-10-03`,
  `/assistant/${threadId}?campaign_id=${campaignId}`,
  '/notifications',
  '/admin',
];
test('audit every registered route, safe gates and actual desktop render with long labels', async ({
  page,
}) => {
  test.setTimeout(60_000);
  await host(page);
  const calls = await fixtures(page);
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  for (const path of routes) {
    await page.goto(path);
    await expect(page.locator('main h1')).toBeVisible();
    await expect(page.locator('main .loading-surface')).toHaveCount(0);
    expect((await new AxeBuilder({ page }).analyze()).violations, path).toEqual([]);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      path,
    ).toBe(true);
  }
  expect(calls.filter((c) => c.method !== 'GET')).toEqual([]);
  expect(errors).toEqual([]);
  await page.goto(`/proposals/${campaignId}/publication`);
  await expect(page.getByText(/Full proposal review unavailable/i)).toBeVisible();
  await page.screenshot({
    path: 'docs/screenshots/f05-desktop-blocked-review-fixture.png',
    fullPage: true,
  });
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Your next move.' })).toBeVisible();
  const measurement = await page.evaluate(() => ({
    paint: performance
      .getEntriesByType('paint')
      .map((e) => ({ name: e.name, start_ms: e.startTime })),
    navigation: performance
      .getEntriesByType('navigation')
      .map((e) => ({ duration_ms: e.duration })),
    resources: performance.getEntriesByType('resource').map((e) => ({
      kind: (e as PerformanceResourceTiming).initiatorType,
      transfer_bytes: (e as PerformanceResourceTiming).transferSize,
    })),
  }));
  mkdirSync('docs/verification', { recursive: true });
  writeFileSync(
    'docs/verification/f05-browser-performance.json',
    JSON.stringify(
      {
        measured_at: new Date().toISOString(),
        context:
          'Unthrottled local Chrome; built frontend with intercepted synthetic API; no approved SLO or production latency claim',
        viewport: page.viewportSize(),
        ...measurement,
      },
      null,
      2,
    ) + '\n',
  );
});
test('mobile long-label reports, warnings, focus and touch controls remain usable', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await host(page);
  await fixtures(page);
  for (const path of [
    '/connections',
    `/analytics/${campaignId}?from=2026-10-01&through=2026-10-03`,
    `/assistant/${threadId}?campaign_id=${campaignId}`,
  ]) {
    await page.goto(path);
    await expect(page.locator('main h1')).toBeVisible();
    await expect(page.locator('main .loading-surface')).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
      true,
    );
  }
  const text = page.getByLabel('Your request');
  await text.focus();
  await page.keyboard.type('Explain saved state');
  expect(await text.evaluate((e) => getComputedStyle(e).outlineStyle)).not.toBe('none');
  const menu = page.getByRole('button', { name: 'Open navigation' });
  const box = await menu.boundingBox();
  expect(box?.width).toBeGreaterThanOrEqual(44);
  expect(box?.height).toBeGreaterThanOrEqual(44);
  await menu.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(menu).toBeFocused();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.goto(`/proposals/${campaignId}/publication`);
  await expect(page.getByText(/Full proposal review unavailable/i)).toBeVisible();
  await page.screenshot({
    path: 'docs/screenshots/f05-mobile-blocked-review-fixture.png',
    fullPage: true,
  });
});
for (const [status, code] of [
  [401, 'UNAUTHENTICATED'],
  [403, 'FORBIDDEN'],
  [404, 'RESOURCE_NOT_FOUND'],
  [409, 'STATE_CONFLICT'],
  [422, 'VALIDATION_FAILED'],
  [429, 'RATE_LIMITED'],
  [502, 'NON_JSON_PROXY'],
] as const) {
  test(`adverse HTTP ${status} is redacted without mutation/retry or invented identity failure`, async ({
    page,
  }) => {
    await host(page);
    await fixtures(page);
    let reads = 0;
    await page.route('**/api/v1/campaigns', (route) => {
      reads++;
      return status === 502
        ? route.fulfill({
            status,
            contentType: 'text/html',
            body: '<h1>Private proxy diagnostic and upstream</h1>',
          })
        : route.fulfill({
            status,
            json: {
              error: { code, message: 'Private server diagnostic', details: [] },
              request_id: supportId,
            },
          });
    });
    await page.goto('/campaigns');
    if (status === 401)
      await expect(page.getByText('Your session has expired', { exact: true })).toBeVisible();
    else await expect(page.locator('main [role=alert]')).toBeVisible();
    await expect(page.getByText(/Private (server|proxy) diagnostic/)).toHaveCount(0);
    expect(reads).toBe(1);
    if (status !== 401)
      await expect(page.getByRole('button', { name: 'Open account menu' })).toBeVisible();
  });
}
test('offline preserves identity and adds no offline financial replay', async ({
  page,
  context,
}) => {
  await host(page);
  const calls = await fixtures(page);
  await page.goto('/campaigns');
  await expect(page.getByLabel('Business status')).toBeVisible();
  await page.unroute('**/api/v1/**');
  await context.setOffline(true);
  await page.getByLabel('Business status').selectOption('PAUSED');
  await expect(page.locator('main [role=alert]')).toBeVisible();
  await expect(page.getByText('Your session has expired', { exact: true })).toHaveCount(0);
  expect(calls.filter((c) => c.method !== 'GET')).toEqual([]);
  await context.setOffline(false);
});
test('seller switch suppresses late in-flight assistant output and clears tab recents', async ({
  page,
}) => {
  await host(page);
  await fixtures(page);
  let release!: () => void;
  const wait = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/messages', async (route) => {
    await wait;
    await route
      .fulfill({
        headers: { 'Content-Type': 'text/event-stream', 'X-Assistant-Operation-ID': operationId },
        body: stream('explain_campaign', 'Former seller private result'),
      })
      .catch(() => {});
  });
  await page.goto(`/assistant/${threadId}?campaign_id=${campaignId}`);
  await page.getByLabel('Your request').fill('Explain stored campaign');
  const sending = page.waitForRequest(
    (r) => r.method() === 'POST' && r.url().endsWith('/messages'),
  );
  await page.getByRole('button', { name: /Send focused request/ }).click();
  await sending;
  await page.evaluate(() => window.dispatchEvent(new Event('acceptance:seller')));
  release();
  await expect(
    page.getByRole('region', { name: 'Saved assistant transcript' }).getByRole('alert'),
  ).toBeVisible();
  await expect(page.getByText('Former seller private result')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Operation completed' })).toHaveCount(0);
});

test('cold help navigation waits for the lazy target and moves keyboard focus', async ({
  page,
}) => {
  await host(page);
  await fixtures(page);
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Your next move.' })).toBeVisible();
  const help = page.getByRole('link', { name: 'Help & account' });
  await help.focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('#support')).toBeFocused();
  await expect(
    page.getByRole('heading', { name: 'A connected workspace starts with your platform' }),
  ).toBeInViewport();
});

test('route regression: missing host preserves distinct access context without data requests', async ({
  page,
}) => {
  const requests: string[] = [];
  page.on('request', (request) => {
    const path = new URL(request.url()).pathname;
    if (path.startsWith('/api/v1/') || path.startsWith('/meta/connections')) requests.push(path);
  });
  const records = [];
  for (const [path, title, requirement] of [
    ['/connections', 'Connections', 'Before connecting an advertising account'],
    ['/campaigns', 'Campaigns', 'Your campaign workspace'],
    ['/campaigns/new', 'Campaign studio', 'What you need to prepare a proposal'],
    [`/campaigns/${campaignId}`, 'Campaign detail', 'Before opening this campaign'],
    [`/proposals/${campaignId}`, 'Proposal review', 'Evidence required for review'],
    ['/analytics', 'Analytics', 'How reporting becomes available'],
    ['/assistant', 'Assistant', 'A focused assistant with your campaign context'],
    ['/notifications', 'Notifications', 'Your notification feed'],
  ]) {
    await page.goto(path!);
    await expect(page.getByRole('heading', { name: title!, exact: true })).toBeVisible();
    await expect(page.getByRole('heading', { name: requirement!, exact: true })).toBeVisible();
    await expect(page.getByRole('link', { name: 'View workspace setup' })).toBeVisible();
    records.push({ path, title, requirement, mode: 'BLOCKED: missing trusted host' });
    if (['/connections', '/campaigns', '/analytics'].includes(path!)) {
      await page.screenshot({
        path: `../docs/verification/evidence/frontend/after-${path!.slice(1)}.png`,
        fullPage: true,
      });
    }
  }
  expect(requests).toEqual([]);
  writeFileSync(
    '../docs/verification/evidence/frontend/routes-after-blocked.json',
    JSON.stringify(records, null, 2),
  );
});

test('route regression: distinct authenticated workflows and their precise API calls survive hard reload', async ({
  page,
}) => {
  test.setTimeout(60_000);
  await host(page);
  const calls = await fixtures(page);
  const cases = [
    {
      path: '/dashboard',
      heading: 'Your next move.',
      content: 'No campaign selected',
      api: '/api/v1/campaigns',
    },
    {
      path: '/connections',
      heading: 'Connected, with care.',
      content: 'Currency isn’t supported',
      api: '/meta/connections/ad-accounts',
    },
    {
      path: '/campaigns',
      heading: 'Campaigns, in context.',
      content: 'Business status',
      api: '/api/v1/campaigns',
    },
    {
      path: '/campaigns/new',
      heading: 'An idea, with intention.',
      content: 'Proposal chapters',
      api: '/meta/connections/ad-accounts',
    },
    {
      path: `/campaigns/${campaignId}`,
      heading: 'Campaign',
      content: 'Current state',
      api: `/api/v1/campaigns/${campaignId}`,
    },
    {
      path: `/proposals/${campaignId}`,
      heading: 'Read every detail.',
      content: 'Full proposal review unavailable',
      api: `/api/v1/campaign-proposals/${campaignId}`,
    },
    {
      path: '/analytics',
      heading: 'Evidence, in perspective.',
      content: 'Choose a shown authorized campaign',
      api: '/api/v1/analytics/campaigns',
    },
    {
      path: `/assistant/${threadId}`,
      heading: 'An answer, with context.',
      content: 'Assistant request controls',
      api: `/api/v1/assistant/threads/${threadId}`,
    },
    {
      path: '/notifications',
      heading: 'The things worth your attention.',
      content: 'Unread',
      api: '/api/v1/notifications',
    },
    {
      path: '/settings',
      heading: 'Your workspace, thoughtfully set.',
      content: 'Table spacing',
      api: null,
    },
    {
      path: '/admin',
      heading: 'Control, with clear boundaries.',
      content: 'Meta writes',
      api: '/api/v1/admin/meta-write-control',
    },
  ];
  const seen: { method: string; path: string }[] = [];
  page.on('request', (r) => seen.push({ method: r.method(), path: new URL(r.url()).pathname }));
  const records = [];
  for (const item of cases) {
    const start = seen.length;
    await page.goto(item.path);
    await expect(page.locator('main h1')).toContainText(item.heading);
    await expect(page.locator('main .loading-surface')).toHaveCount(0);
    const semantic = page
      .locator('main')
      .getByText(item.content, { exact: false })
      .or(page.locator('main').getByLabel(item.content, { exact: false }));
    await expect(semantic.first()).toBeVisible();
    if (item.api)
      await expect
        .poll(() => seen.slice(start).some((r) => r.method === 'GET' && r.path === item.api))
        .toBe(true);
    await page.reload();
    await expect(page.locator('main h1')).toContainText(item.heading);
    records.push({
      ...item,
      mode: 'SIMULATED identities and provider/API fixtures; built production artifact',
      requests: seen.slice(start),
    });
  }
  expect(calls.filter((c) => c.method !== 'GET')).toEqual([]);
  writeFileSync(
    '../docs/verification/evidence/frontend/routes-functional.json',
    JSON.stringify(records, null, 2),
  );
  await page.goto('/campaigns');
  await page
    .getByRole('navigation')
    .getByRole('link', { name: 'Connections', exact: true })
    .first()
    .click();
  await expect(page).toHaveURL(/\/connections$/);
  await page.goBack();
  await expect(page.locator('main h1')).toHaveText('Campaigns, in context.');
  await page.goForward();
  await expect(page.locator('main h1')).toHaveText('Connected, with care.');
  await page.goto('/not-a-feature');
  await expect(page.locator('main')).toContainText('not');
  await expect(page.locator('main h1')).not.toHaveText('Your next move.');
});

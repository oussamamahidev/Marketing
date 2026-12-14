import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { campaign, campaignId } from '../src/test/monitoringData';
import {
  thread,
  threadId,
  operationId,
  stream,
  receipt,
  notification,
  notificationId,
  nextNotificationId,
} from '../src/test/assistantData';
import type { Intent } from '../src/features/assistant/contracts';
interface Call {
  method: string;
  path: string;
  query: URLSearchParams;
  body: unknown;
  key: string | null;
}
async function fixture(page: Page, mode = 'normal', admin = false) {
  const calls: Call[] = [];
  await page.addInitScript(
    ({ admin }) => {
      window.marocAffiliateHost = {
        version: 1,
        getSession: async () => ({
          sellerId: '22222222-2222-4222-8222-222222222222',
          principalId: '11111111-1111-4111-8111-111111111111',
          roles: ['ads_admin'],
          permissions: [],
          isPlatformAdmin: admin,
          displayName: 'F04 isolated fixture seller',
        }),
        getAccessToken: async () => 'fixture-bearer',
        subscribe: () => () => {},
      };
    },
    { admin },
  );
  let disabled = true,
    version = 1,
    acknowledgments = 0,
    controlWrites = 0;
  await page.route('**/meta/**', (route) => route.fulfill({ json: [] }));
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request(),
      url = new URL(request.url()),
      path = url.pathname;
    calls.push({
      method: request.method(),
      path,
      query: url.searchParams,
      body: request.postDataJSON(),
      key: request.headers()['idempotency-key'] ?? null,
    });
    if (path === '/api/v1/campaigns')
      return route.fulfill({ json: { items: [campaign], next_cursor: null } });
    if (path === `/api/v1/campaigns/${campaignId}`) return route.fulfill({ json: campaign });
    if (path === '/api/v1/assistant/threads' && request.method() === 'POST')
      return route.fulfill({ status: 201, json: thread });
    if (path === `/api/v1/assistant/threads/${threadId}`)
      return route.fulfill({ json: { thread, messages: [] } });
    if (path.endsWith('/messages')) {
      const body = request.postDataJSON() as { intent: Intent };
      return route.fulfill({
        headers: { 'Content-Type': 'text/event-stream', 'X-Assistant-Operation-ID': operationId },
        body:
          mode === 'header-only'
            ? ''
            : stream(body.intent, '<img src=x onerror=alert(1)> escaped fixture answer · مرحبا'),
      });
    }
    if (path.includes('/operations/')) return route.fulfill({ json: receipt('explain_campaign') });
    if (path === '/api/v1/notifications') {
      const item = { ...notification, read_at: acknowledgments ? '2026-10-12T00:00:00Z' : null };
      return route.fulfill({
        json: {
          items:
            url.searchParams.get('unread_only') === 'true' && acknowledgments
              ? []
              : [
                  url.searchParams.has('cursor')
                    ? { ...item, notification_id: nextNotificationId }
                    : item,
                ],
          next_cursor:
            acknowledgments || url.searchParams.has('cursor') ? null : nextNotificationId,
        },
      });
    }
    if (path === `/api/v1/notifications/${notificationId}/read`) {
      acknowledgments++;
      return route.fulfill({ json: { ...notification, read_at: '2026-10-12T00:00:00Z' } });
    }
    if (path === '/api/v1/admin/meta-write-control') {
      if (request.method() === 'PUT') {
        controlWrites++;
        if (mode === 'stale' && controlWrites === 1) {
          version = 3;
          return route.fulfill({
            status: 409,
            json: {
              error: { code: 'STATE_CONFLICT', message: 'Changed', details: [] },
              request_id: '55555555-5555-4555-8555-555555555555',
            },
          });
        }
        disabled = (request.postDataJSON() as { disabled: boolean }).disabled;
        version++;
      }
      return route.fulfill({ json: { disabled, version, updated_at: '2026-10-12T00:00:00Z' } });
    }
    return route.fulfill({ status: 404, json: {} });
  });
  return calls;
}
test('four-intent workbench uses one keyed POST, safe nested results and no financial chat actions', async ({
  page,
}) => {
  const calls = await fixture(page);
  await page.goto(`/assistant/${threadId}?campaign_id=${campaignId}`);
  await expect(page.getByRole('heading', { name: 'An answer, with context.' })).toBeVisible();
  for (const name of [
    'Explain campaign',
    'Inspect metrics',
    'View recommendations',
    'Draft a proposal',
  ])
    await expect(page.getByRole('button', { name: new RegExp(name) })).toBeVisible();
  await page.getByLabel('Your request').fill('Explain this campaign');
  await page.getByRole('button', { name: /Send focused request/ }).click();
  await expect(page.getByRole('heading', { name: 'Operation completed' })).toBeVisible();
  await expect(
    page.getByText('<img src=x onerror=alert(1)> escaped fixture answer · مرحبا'),
  ).toBeVisible();
  await expect(page.locator('img[src=x]')).toHaveCount(0);
  await expect(page.getByRole('link', { name: 'Open campaign', exact: true })).toHaveAttribute(
    'href',
    `/campaigns/${campaignId}`,
  );
  const writes = calls.filter((call) => call.method === 'POST');
  expect(writes).toHaveLength(1);
  expect(writes[0]?.key).toBeTruthy();
  expect(writes[0]?.body).toEqual({
    intent: 'explain_campaign',
    text: 'Explain this campaign',
    campaign_id: campaignId,
  });
  expect(calls.some((call) => /publish|approvals|pause|resume/.test(call.path))).toBe(false);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    window.scrollTo(0, 0);
  });
  await page.screenshot({
    path: 'docs/screenshots/f04-desktop-assistant-fixture.png',
    fullPage: true,
  });
});
test('metrics and advice intents preserve their exact contexts and safe destinations', async ({
  page,
}) => {
  const calls = await fixture(page);
  await page.goto(
    `/assistant/${threadId}?campaign_id=${campaignId}&from=2026-10-01&through=2026-10-03`,
  );
  await page.getByRole('button', { name: /Inspect metrics/ }).click();
  await page.getByLabel('Your request').fill('Inspect persisted metrics');
  await page.getByRole('button', { name: /Send focused request/ }).click();
  await expect(page.getByRole('heading', { name: 'Persisted evidence' })).toBeVisible();
  expect(calls.find((call) => call.path.endsWith('/messages'))?.body).toEqual({
    intent: 'inspect_metrics',
    text: 'Inspect persisted metrics',
    campaign_id: campaignId,
    date_start: '2026-10-01',
    date_end: '2026-10-04',
  });
  await page.getByRole('button', { name: /View recommendations/ }).click();
  await page.getByLabel('Your request').fill('Read saved recommendations');
  await page.getByRole('button', { name: /Send focused request/ }).click();
  await expect(page.getByRole('link', { name: 'Open full campaign advice' })).toHaveAttribute(
    'href',
    `/campaigns/${campaignId}`,
  );
  const writes = calls.filter((call) => call.path.endsWith('/messages'));
  expect(writes).toHaveLength(2);
  expect(writes[1]?.body).toEqual({
    intent: 'list_recommendations',
    text: 'Read saved recommendations',
    campaign_id: campaignId,
  });
  expect(writes[0]?.key).not.toBe(writes[1]?.key);
});
test('header-only EOF recovers by durable GET and does not resend', async ({ page }) => {
  const calls = await fixture(page, 'header-only');
  await page.goto(`/assistant/${threadId}?campaign_id=${campaignId}`);
  await page.getByLabel('Your request').fill('Inspect the outcome');
  await page.getByRole('button', { name: /Send focused request/ }).click();
  await expect(page.getByRole('heading', { name: 'Operation completed' })).toBeVisible();
  expect(calls.filter((call) => call.path.endsWith('/messages'))).toHaveLength(1);
  expect(
    calls.some((call) => call.method === 'GET' && call.path.endsWith(`/operations/${operationId}`)),
  ).toBe(true);
});
test('notification cursor/unread filtering and deliberate no-body mark-read are truthful', async ({
  page,
}) => {
  const calls = await fixture(page);
  await page.goto('/notifications');
  await expect(
    page.getByText('1 notifications loaded in this page · 1 unread in this page'),
  ).toBeVisible();
  await expect(
    page.getByRole('link', { name: 'Notifications: unread records observed' }),
  ).toBeVisible();
  expect(calls.filter((call) => call.method === 'POST')).toHaveLength(0);
  await page
    .getByRole('navigation', { name: 'Notification pages' })
    .getByRole('button', { name: 'Next' })
    .click();
  await expect
    .poll(() => calls.some((call) => call.query.get('cursor') === nextNotificationId))
    .toBe(true);
  await page.getByLabel('Unread only').check();
  await expect.poll(() => new URL(page.url()).searchParams.has('cursor')).toBe(false);
  await page.getByRole('button', { name: 'Mark read' }).click();
  await expect(
    page.getByRole('heading', { name: 'Nothing in this page needs your attention' }),
  ).toBeVisible();
  const writes = calls.filter((call) => call.path.endsWith('/read'));
  expect(writes).toHaveLength(1);
  expect(writes[0]?.body).toBeNull();
  expect(calls.some((call) => call.path.includes('/admin/'))).toBe(false);
});
test('platform admin and permission are both required; seller admin makes no control request', async ({
  page,
}) => {
  const calls = await fixture(page);
  await page.goto('/admin');
  await expect(page.getByRole('heading', { name: 'This space is restricted' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Admin controls' })).toHaveCount(0);
  expect(calls.some((call) => call.path.includes('/admin/'))).toBe(false);
});
test('global control confirmation is sober and stale conflicts need a fresh explicit action', async ({
  page,
}) => {
  const calls = await fixture(page, 'stale', true);
  await page.goto('/admin');
  await page.getByRole('button', { name: 'Review enabling Meta writes' }).click();
  await expect(page.getByRole('dialog')).toContainText('This is a global admission change');
  expect(calls.filter((call) => call.method === 'PUT')).toHaveLength(0);
  await page.getByRole('button', { name: 'Confirm global enable' }).click();
  await expect(page.getByText(/The version changed. Review the fresh state/)).toBeVisible();
  expect(calls.filter((call) => call.method === 'PUT')).toHaveLength(1);
  await expect(page.getByLabel('Global Meta writes: disabled')).toBeVisible();
  await page.getByRole('button', { name: 'Review enabling Meta writes' }).click();
  await expect(page.getByRole('dialog')).toContainText('3');
  await page.getByRole('button', { name: 'Confirm global enable' }).click();
  await expect(page.getByLabel('Global Meta writes: enabled')).toBeVisible();
  expect(calls.filter((call) => call.method === 'PUT').map((call) => call.body)).toEqual([
    { disabled: false, expected_version: 1 },
    { disabled: false, expected_version: 3 },
  ]);
});
test('mobile workbench remains keyboard usable without overflow or fictional token animation', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await fixture(page);
  await page.goto(`/assistant/${threadId}?campaign_id=${campaignId}`);
  await page.getByLabel('Your request').fill('Explain stored state');
  await page.getByRole('button', { name: /Send focused request/ }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { name: 'Operation completed' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    window.scrollTo(0, 0);
  });
  await page.screenshot({
    path: 'docs/screenshots/f04-mobile-assistant-fixture.png',
    fullPage: true,
  });
});

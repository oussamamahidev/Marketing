import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import {
  campaign,
  campaignId,
  productId,
  secondId,
  report,
  daily,
  run,
} from '../src/test/monitoringData';
const period = 'from=2026-10-01&through=2026-10-03';
interface Call {
  path: string;
  query: URLSearchParams;
  method: string;
  key: string | null;
  body: unknown;
}
async function fixture(page: Page, mode = 'normal') {
  const calls: Call[] = [];
  let current = { ...campaign };
  await page.addInitScript(
    ({ productId }) => {
      window.marocAffiliateHost = {
        version: 1,
        getSession: async () => ({
          sellerId: '22222222-2222-4222-8222-222222222222',
          principalId: '11111111-1111-4111-8111-111111111111',
          roles: ['ads_manager'],
          permissions: [],
          isPlatformAdmin: false,
          displayName: 'Fixture seller',
        }),
        getAccessToken: async () => 'fixture-bearer',
        subscribe: () => () => {},
        catalog: {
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
          listCreatives: async () => [],
        },
      };
    },
    { productId },
  );
  await page.route('**/meta/**', async (route) => {
    const path = new URL(route.request().url()).pathname;
    await route.fulfill({
      json: path.endsWith('/ad-accounts')
        ? [
            {
              external_account_id: 'act_fixture',
              name: 'Fixture MAD account',
              currency: 'MAD',
              is_active: true,
            },
          ]
        : [],
    });
  });
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request(),
      url = new URL(request.url()),
      path = url.pathname;
    calls.push({
      path,
      query: url.searchParams,
      method: request.method(),
      key: request.headers()['idempotency-key'] ?? null,
      body: request.postDataJSON(),
    });
    if (path === '/api/v1/campaigns')
      return route.fulfill({
        json: {
          items: [url.searchParams.has('cursor') ? { ...current, campaign_id: secondId } : current],
          next_cursor: url.searchParams.has('cursor') ? null : secondId,
        },
      });
    if (path === `/api/v1/campaigns/${campaignId}`) return route.fulfill({ json: current });
    if (path === `/api/v1/campaigns/${campaignId}/recommendations`)
      return route.fulfill({ json: { items: mode === 'running' ? [] : [run], next_cursor: null } });
    if (path === `/api/v1/campaigns/${campaignId}/analyze`)
      return route.fulfill({ status: 202, json: { ...run, status: 'RUNNING', diagnosis: null } });
    if (path.endsWith('/pause') || path.endsWith('/resume')) {
      const action = path.endsWith('/pause') ? 'PAUSE' : 'RESUME';
      if (mode === 'uncertain') {
        current = {
          ...current,
          status: 'RECONCILIATION_REQUIRED',
          external_status: 'PAUSED',
          upstream_state_warning: 'UPSTREAM_STATE_UNCERTAIN',
        };
        return route.fulfill({ status: 202, json: { action, changed: false, campaign: current } });
      }
      current = {
        ...current,
        status: action === 'PAUSE' ? 'PAUSED' : 'ACTIVE',
        external_status: action === 'PAUSE' ? 'PAUSED' : 'ACTIVE',
      };
      return route.fulfill({ json: { action, changed: true, campaign: current } });
    }
    if (path === '/api/v1/analytics/campaigns')
      return route.fulfill({
        json: {
          items: [
            {
              ...report,
              date_start: url.searchParams.get('date_start'),
              date_end: url.searchParams.get('date_end'),
            },
          ],
          next_cursor: null,
        },
      });
    if (path.endsWith('/daily'))
      return route.fulfill({
        json: {
          items:
            mode === 'paged'
              ? url.searchParams.has('cursor')
                ? [daily[2]]
                : daily.slice(0, 2)
              : daily,
          next_cursor: mode === 'paged' && !url.searchParams.has('cursor') ? '2026-10-02' : null,
        },
      });
    if (path === `/api/v1/analytics/campaigns/${campaignId}`)
      return route.fulfill({
        json: {
          ...report,
          date_start: url.searchParams.get('date_start'),
          date_end: url.searchParams.get('date_end'),
        },
      });
    return route.fulfill({ status: 404, json: {} });
  });
  return calls;
}
test('campaign filters use actual contracts and reset the UUID cursor', async ({ page }) => {
  const calls = await fixture(page);
  await page.goto(`/campaigns?status=ACTIVE&cursor=${campaignId}`);
  await page.getByLabel('Business status').selectOption('PAUSED');
  await expect
    .poll(() =>
      calls
        .filter((c) => c.path === '/api/v1/campaigns')
        .at(-1)
        ?.query.get('status'),
    )
    .toBe('PAUSED');
  expect(
    calls
      .filter((c) => c.path === '/api/v1/campaigns')
      .at(-1)
      ?.query.has('cursor'),
  ).toBe(false);
  await page.getByLabel('Authorized product', { exact: true }).selectOption(productId);
  await page.getByLabel('Advertising account', { exact: true }).selectOption('act_fixture');
  await page.getByLabel('Created from instant (UTC, inclusive)').fill('2026-10-01T09:30');
  await expect
    .poll(() =>
      calls
        .filter((c) => c.path === '/api/v1/campaigns')
        .at(-1)
        ?.query.get('created_from'),
    )
    .toBe('2026-10-01T09:30:00.000Z');
  expect(calls.some((c) => c.query.has('q') || c.query.has('search'))).toBe(false);
});
test('editorial report preserves percent units, null gaps and snapshot provenance', async ({
  page,
}) => {
  await fixture(page);
  await page.goto(`/analytics/${campaignId}?${period}`);
  await expect(page.getByRole('heading', { name: 'Delivery, with its context.' })).toBeVisible();
  await expect(page.getByText('10%', { exact: true })).toBeVisible();
  await expect(page.getByText('MAD 20.00333333 / delivered order', { exact: true })).toBeVisible();
  await expect(page.getByText('zero ad spend', { exact: true })).toBeVisible();
  await page.locator('.trend-svg circle').first().focus();
  await expect(page.locator('.plot-tooltip').first()).toContainText('2026-10-01 UTC');
  await page.getByText('How to read this period · provenance and completeness').click();
  await expect(page.getByText(report.performance_observed_at!, { exact: true })).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    window.scrollTo(0, 0);
  });
  await page.screenshot({
    path: 'docs/screenshots/f03-desktop-report-fixture.png',
    fullPage: true,
  });
});
test('daily paging uses a date cursor independent of collection UUID cursors', async ({ page }) => {
  const calls = await fixture(page, 'paged');
  await page.goto(`/analytics/${campaignId}?${period}`);
  await page
    .getByRole('navigation', { name: 'Daily date pages' })
    .getByRole('button', { name: 'Next' })
    .click();
  await expect
    .poll(() =>
      calls
        .filter((c) => c.path.endsWith('/daily'))
        .at(-1)
        ?.query.get('cursor'),
    )
    .toBe('2026-10-02');
  await page.getByLabel('Through date (UTC, inclusive)').fill('2026-10-05');
  await expect.poll(() => new URL(page.url()).searchParams.has('day_cursor')).toBe(false);
  await expect
    .poll(() =>
      calls
        .filter((c) => c.path.endsWith('/daily'))
        .at(-1)
        ?.query.get('date_end'),
    )
    .toBe('2026-10-06');
});
test('ambiguous pause keeps local reconciliation and blocks resume despite external PAUSED', async ({
  page,
}) => {
  const calls = await fixture(page, 'uncertain');
  await page.goto(`/campaigns/${campaignId}?${period}`);
  await page.getByRole('button', { name: 'Pause campaign' }).click();
  await page.getByRole('button', { name: 'Confirm pause' }).click();
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(page.getByText('Campaign action is unresolved', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Resume campaign' })).toBeDisabled();
  await page.getByRole('button', { name: 'Refresh campaign state' }).click();
  await expect(page.getByRole('button', { name: 'Pause campaign' })).toBeDisabled();
  expect(calls.filter((c) => c.path.endsWith('/pause'))).toHaveLength(1);
  expect(calls.find((c) => c.path.endsWith('/pause'))?.body).toBeNull();
});
test('analysis is explicit, metered and advisory with no invented status or apply action', async ({
  page,
}) => {
  const calls = await fixture(page, 'running');
  await page.goto(`/campaigns/${campaignId}?${period}`);
  await expect(
    page.getByRole('heading', { name: 'No saved diagnosis in this page' }),
  ).toBeVisible();
  expect(calls.filter((c) => c.path.endsWith('/analyze'))).toHaveLength(0);
  await page.getByRole('button', { name: 'Request analysis' }).click();
  await page.getByRole('button', { name: 'Confirm analysis' }).click();
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(page.getByText('Run not present in this page', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Refresh recommendations' }).click();
  const writes = calls.filter((c) => c.path.endsWith('/analyze'));
  expect(writes).toHaveLength(1);
  expect(writes[0]?.key).toBeTruthy();
  expect(writes[0]?.body).toEqual({ date_start: '2026-10-01', date_end: '2026-10-04' });
  expect(calls.some((c) => c.path.includes('/runs/'))).toBe(false);
  await expect(page.getByRole('button', { name: /Apply recommendation/ })).toHaveCount(0);
});
test('mobile report has keyboard interpretation, reduced motion and no page overflow', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await fixture(page);
  await page.goto(`/analytics/${campaignId}?${period}`);
  await expect(page.getByRole('table', { name: /Daily observations/ })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    window.scrollTo(0, 0);
  });
  await page.screenshot({ path: 'docs/screenshots/f03-mobile-report-fixture.png', fullPage: true });
});

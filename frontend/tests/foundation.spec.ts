import { expect, test, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import type { HostSession } from '../src/features/auth/host';

const sellerA = '22222222-2222-4222-8222-222222222222';
const sellerB = '33333333-3333-4333-8333-333333333333';
const connectionId = '44444444-4444-4444-8444-444444444444';
const connection = {
  connection_id: connectionId,
  status: 'CONNECTED',
  scopes: ['ads_read'],
  expires_at: null,
  created_at: '2026-10-01T12:00:00Z',
};
const account = {
  external_account_id: 'act_fixture',
  name: 'Fixture MAD account',
  currency: 'MAD',
  is_active: true,
};
function session(overrides: Partial<HostSession> = {}): HostSession {
  return {
    sellerId: sellerA,
    principalId: '11111111-1111-4111-8111-111111111111',
    roles: ['ads_manager'],
    permissions: [],
    isPlatformAdmin: false,
    displayName: 'Fixture seller',
    ...overrides,
  };
}

// These fixtures exist only in the browser test process; they are never app imports.
async function host(page: Page, initial: HostSession = session()) {
  await page.addInitScript((value) => {
    let current: typeof value | null = value;
    const listeners = new Set<() => void>();
    window.marocAffiliateHost = {
      version: 1,
      getSession: async () => current,
      getAccessToken: async () => `browser-fixture-${current?.sellerId ?? 'none'}`,
      subscribe(listener) {
        listeners.add(listener);
        return () => {
          listeners.delete(listener);
        };
      },
      signOut: async () => {
        current = null;
        for (const listener of listeners) listener();
      },
    };
    window.addEventListener('fixture:identity', (event) => {
      current = (event as CustomEvent<typeof value | null>).detail;
      for (const listener of listeners) listener();
    });
  }, initial);
}
async function api(
  page: Page,
  options: { currency?: string; disconnectFails?: boolean; expire?: boolean } = {},
) {
  let revoked = false;
  let deletes = 0;
  await page.route('**/meta/connections**', async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const headers = { 'Content-Type': 'application/json' };
    if (options.expire)
      return route.fulfill({
        status: 401,
        headers,
        body: JSON.stringify({
          error: { code: 'UNAUTHENTICATED', message: 'Private upstream text', details: [] },
          request_id: '55555555-5555-4555-8555-555555555555',
        }),
      });
    if (request.method() === 'DELETE' && path === `/meta/connections/${connectionId}`) {
      deletes++;
      revoked = true;
      return options.disconnectFails
        ? route.fulfill({
            status: 503,
            headers,
            body: JSON.stringify({
              error: {
                code: 'DEPENDENCY_UNAVAILABLE',
                message: 'Private vault detail',
                details: [],
              },
              request_id: '55555555-5555-4555-8555-555555555555',
            }),
          })
        : route.fulfill({ status: 204 });
    }
    if (path === '/meta/connections/ad-accounts')
      return route.fulfill({
        status: 200,
        headers,
        body: JSON.stringify([
          { ...account, name: 'Integration fixture account', currency: options.currency ?? 'MAD' },
        ]),
      });
    if (path === '/meta/connections')
      return route.fulfill({
        status: 200,
        headers,
        body: JSON.stringify([{ ...connection, status: revoked ? 'REVOKED' : 'CONNECTED' }]),
      });
    return route.abort();
  });
  await page.route('**/api/v1/campaigns**', (route) =>
    route.fulfill({ json: { items: [], next_cursor: null } }),
  );
  return { deletes: () => deletes };
}

test('boots without identity and preserves honest setup states', async ({ page }) => {
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Your next move.' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Set up your workspace' })).toBeVisible();
  await expect(page.getByRole('textbox', { name: /password/i })).toHaveCount(0);
  await expect(page.getByText(/Delivered-order ROAS/)).toHaveCount(0);
  const issues = await new AxeBuilder({ page }).analyze();
  expect(issues.violations).toEqual([]);
  await page.screenshot({ path: 'docs/screenshots/f01-desktop-setup.png', fullPage: true });
});

test('renders currency blockers and restores focus after a keyboard dialog', async ({ page }) => {
  await host(page);
  await api(page, { currency: 'USD' });
  await page.goto('/connections');
  await expect(page.getByText('Currency isn’t supported')).toBeVisible();
  const trigger = page.getByRole('button', { name: 'Connect an account' });
  await trigger.focus();
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  await page.keyboard.press('Tab');
  await expect(dialog.locator(':focus')).toHaveCount(1);
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expect(trigger).toBeFocused();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
});

test('sends one confirmed DELETE, handles 204 and observes the revoked read', async ({ page }) => {
  await host(page);
  const harness = await api(page);
  await page.goto('/connections');
  await page.getByRole('button', { name: 'Disconnect', exact: true }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  expect(harness.deletes()).toBe(0);
  await page.getByRole('button', { name: 'Confirm disconnect' }).click();
  await expect(page.getByLabel('Meta connection: revoked')).toBeVisible();
  expect(harness.deletes()).toBe(1);
  await expect(page.getByRole('button', { name: 'Disconnect', exact: true })).toHaveCount(0);
});

test('refetches after a failed disconnect without retrying or claiming rollback', async ({
  page,
}) => {
  await host(page);
  const harness = await api(page, { disconnectFails: true });
  await page.goto('/connections');
  await page.getByRole('button', { name: 'Disconnect', exact: true }).click();
  await page.getByRole('button', { name: 'Confirm disconnect' }).click();
  await expect(page.getByRole('alert')).toBeVisible();
  await expect(page.getByLabel('Meta connection: revoked')).toBeVisible();
  await expect(page.getByText('Private vault detail')).toHaveCount(0);
  expect(harness.deletes()).toBe(1);
});

test('viewer cannot prepare a campaign', async ({ page }) => {
  await host(page, session({ roles: ['ads_viewer'] }));
  await api(page);
  await page.goto('/campaigns/new');
  await expect(page.getByRole('heading', { name: 'This space is restricted' })).toBeVisible();
});

test('a 401 removes seller content and returns to the existing identity boundary', async ({
  page,
}) => {
  await host(page);
  await api(page, { expire: true });
  await page.goto('/connections');
  await expect(page.getByText('Private upstream text')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: /session|sign in|platform/i })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Disconnect', exact: true })).toHaveCount(0);
});

test('a late seller-A read cannot replace seller-B account data', async ({ page }) => {
  await host(page);
  await api(page);
  let firstResolve: (() => void) | undefined;
  const firstStarted = new Promise<void>((resolve) => {
    firstResolve = resolve;
  });
  let release: (() => void) | undefined;
  const paused = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/meta/connections/ad-accounts', async (route) => {
    const isA = route.request().headers().authorization?.includes(sellerA);
    if (isA) {
      firstResolve?.();
      await paused;
    }
    await route
      .fulfill({ json: [{ ...account, name: isA ? 'SELLER A PRIVATE' : 'Seller B account' }] })
      .catch(() => {});
  });
  await page.goto('/connections');
  await firstStarted;
  await page.evaluate(
    (value) => window.dispatchEvent(new CustomEvent('fixture:identity', { detail: value })),
    session({ sellerId: sellerB, displayName: 'Seller B' }),
  );
  await expect(page.getByText('Seller B account', { exact: true })).toBeVisible();
  release?.();
  await expect(page.getByText('SELLER A PRIVATE')).toHaveCount(0);
});

test('mobile navigation has keyboard access, no page overflow and reduced motion', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await host(page);
  await api(page);
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Your next move.' })).toBeVisible();
  await page.getByRole('button', { name: 'Open navigation' }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.getByRole('dialog').getByRole('link', { name: 'Connections', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Connected, with care.' })).toBeVisible();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({
    path: 'docs/screenshots/f01-mobile-connections-fixture.png',
    fullPage: true,
  });
});

test('authenticated overview remains evidence-free when no campaign is selected', async ({
  page,
}) => {
  await host(page);
  await api(page);
  await page.goto('/dashboard');
  await expect(page.getByLabel('No campaign selected')).toHaveCount(3);
  await expect(page.getByText('No campaigns in this view')).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({
    path: 'docs/screenshots/f01-desktop-workspace-fixture.png',
    fullPage: true,
  });
});

test('seller advertising administrator remains outside platform controls', async ({ page }) => {
  await host(page, session({ roles: ['ads_admin'] }));
  await api(page);
  await page.goto('/admin');
  await expect(page.getByRole('heading', { name: 'This space is restricted' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Admin controls' })).toHaveCount(0);
});

test('browser network failure keeps identity and displays safe access guidance', async ({
  page,
}) => {
  await host(page);
  await page.route('**/meta/connections**', (route) => route.abort('failed'));
  await page.goto('/connections');
  await expect(page.getByText('Could not reach the API.', { exact: false }).first()).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Connected, with care.' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Your session has expired' })).toHaveCount(0);
});

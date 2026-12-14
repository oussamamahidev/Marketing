import { expect, test, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
const draftId = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const productId = '66666666-6666-4666-8666-666666666666';
const creativeId = '77777777-7777-4777-8777-777777777777';
const actor = '11111111-1111-4111-8111-111111111111';
const generated = {
  draft_id: draftId,
  product_id: productId,
  creative_id: creativeId,
  ad_account_id: 'act_fixture',
  goal: 'TRAFFIC',
  budget_centimes: 9000,
  instructions: 'Ground the copy.',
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
    evidence: ['Authorized fixture context.'],
    prompt_version: 'fixture-prompt-v1',
    model_version: 'fixture-model-v1',
  },
  ai_prompt_version: 'fixture-prompt-v1',
  ai_model_version: 'fixture-model-v1',
  ai_input_tokens: 80,
  ai_output_tokens: 40,
  ai_estimated_cost_centimes: 1,
};
const approval = {
  approval_id: 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
  draft_id: draftId,
  proposal_version: 1,
  payload_hash: 'a'.repeat(64),
  status: 'PENDING',
  requested_by: actor,
  requested_at: '2026-10-01T12:01:00Z',
  expires_at: '2036-10-01T12:31:00Z',
  decided_by: null,
  decided_at: null,
};
async function fixture(page: Page, outcome: 'published' | 'pending' | 'unknown' = 'published') {
  await page.addInitScript(
    ({ actor, productId, creativeId }) => {
      window.marocAffiliateHost = {
        version: 1,
        getSession: async () => ({
          sellerId: '22222222-2222-4222-8222-222222222222',
          principalId: actor,
          roles: ['ads_admin'],
          permissions: [],
          isPlatformAdmin: false,
          displayName: 'Fixture seller',
        }),
        getAccessToken: async () => 'isolated-browser-fixture',
        subscribe: () => () => {},
        catalog: {
          approvedMediaOrigins: [],
          listProducts: async () => [
            {
              productId,
              title: 'Authorized product',
              availableUnits: null,
              grossMarginPct: null,
              thumbnailUrl: null,
            },
          ],
          listCreatives: async () => [
            {
              productId,
              creativeId,
              title: 'Authorized creative',
              status: 'APPROVED',
              mediaUrl: null,
            },
          ],
        },
      };
    },
    { actor, productId, creativeId },
  );
  const base = {
    draft_id: generated.draft_id,
    product_id: generated.product_id,
    creative_id: generated.creative_id,
    ad_account_id: generated.ad_account_id,
    goal: generated.goal,
    budget_centimes: generated.budget_centimes,
    instructions: generated.instructions,
    status: generated.status,
    version: generated.version,
    created_at: generated.created_at,
    updated_at: generated.updated_at,
  };
  let draft = { ...base };
  const calls: { path: string; key?: string; body: string | null }[] = [];
  await page.route('**/meta/**', (route) =>
    new URL(route.request().url()).pathname === '/meta/connections/ad-accounts'
      ? route.fulfill({
          json: [
            {
              external_account_id: 'act_fixture',
              name: 'Authorized MAD account',
              currency: 'MAD',
              is_active: true,
            },
          ],
        })
      : route.fulfill({ json: [] }),
  );
  // Every API path is intercepted. No test request can reach a real financial backend.
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const method = request.method();
    if (method === 'POST')
      calls.push({ path, key: request.headers()['idempotency-key'], body: request.postData() });
    if (path.endsWith('/generate')) return route.fulfill({ status: 201, json: generated });
    if (path.endsWith('/approvals')) {
      draft = { ...draft, status: 'PENDING_APPROVAL', version: 2 };
      return route.fulfill({ status: 201, json: approval });
    }
    if (path.endsWith('/decision')) {
      draft = { ...draft, status: 'APPROVED', version: 3 };
      return route.fulfill({
        json: {
          ...approval,
          status: 'APPROVED',
          decided_by: actor,
          decided_at: '2026-10-01T12:02:00Z',
        },
      });
    }
    if (path.endsWith('/publish')) {
      draft = { ...draft, status: outcome === 'published' ? 'PUBLISHED' : 'EXECUTING', version: 4 };
      return outcome === 'unknown'
        ? route.fulfill({
            status: 500,
            json: {
              error: { code: 'INTERNAL_ERROR', message: 'Private diagnostic', details: [] },
              request_id: '55555555-5555-4555-8555-555555555555',
            },
          })
        : route.fulfill({
            status: outcome === 'pending' ? 202 : 201,
            json: {
              execution_id: 'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
              draft_id: draftId,
              approval_id: approval.approval_id,
              status: outcome === 'pending' ? 'EXECUTING' : 'PUBLISHED',
              requested_at: generated.created_at,
              updated_at: generated.updated_at,
              external_campaign_id: 'fixture-campaign',
              external_ad_set_id: 'fixture-adset',
              external_creative_id: 'fixture-creative',
              external_ad_id: 'fixture-ad',
              external_status: 'PAUSED',
              failure_code: null,
            },
          });
    }
    if (path === `/api/v1/campaigns/${draftId}`)
      return route.fulfill({
        json: {
          campaign_id: draftId,
          product_id: productId,
          ad_account_id: 'act_fixture',
          status: draft.status === 'EXECUTING' ? 'PUBLISHING' : 'PAUSED',
          created_at: generated.created_at,
          updated_at: generated.updated_at,
          external_campaign_id: 'fixture-campaign',
          external_status: 'PAUSED',
          failure_code: null,
          upstream_state_warning: null,
        },
      });
    if (path === `/api/v1/campaign-proposals/${draftId}`) return route.fulfill({ json: draft });
    if (path === '/api/v1/campaign-proposals') return route.fulfill({ json: [draft] });
    if (path === '/api/v1/campaigns')
      return route.fulfill({ json: { items: [], next_cursor: null } });
    return route.fulfill({ status: 404, json: {} });
  });
  return calls;
}
async function generate(page: Page) {
  await page.goto('/campaigns/new');
  await page.getByLabel('Advertising account').selectOption('act_fixture');
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByRole('button', { name: /Authorized product/ }).click();
  await page.getByRole('button', { name: 'Choose creative' }).click();
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByLabel('Daily budget (MAD)').fill('75.00');
  await page.getByLabel('Seller instructions').fill('Ground the copy.');
  await page.getByRole('button', { name: 'Generate proposal' }).click();
  await expect(page.getByRole('heading', { name: generated.ai_proposal.headline })).toBeVisible();
}
async function approve(page: Page) {
  await page.getByRole('button', { name: 'Request approval', exact: true }).click();
  await page.getByRole('button', { name: 'Confirm approval request' }).click();
  await expect(page.getByRole('heading', { name: 'A deliberate decision.' })).toBeVisible();
  await page.getByRole('button', { name: 'Approve this proposal' }).click();
  await page.getByRole('button', { name: 'Confirm decision' }).click();
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(page.locator('#main-content').getByLabel('Approval: approved')).toBeVisible();
  await page.getByRole('link', { name: 'Review publication' }).click();
  await expect(page.getByRole('heading', { name: 'Before anything is published.' })).toBeVisible();
}
test('isolated full review follows returned values and survives route navigation only', async ({
  page,
}) => {
  const calls = await fixture(page);
  await generate(page);
  await expect(page.getByText('MA, Casablanca')).toBeVisible();
  expect(calls).toHaveLength(1);
  expect(calls[0]?.path).toBe('/api/v1/campaign-proposals/generate');
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({
    path: 'docs/screenshots/f02-desktop-review-fixture.png',
    fullPage: true,
  });
  await page.reload();
  await expect(page.getByText('Full proposal review unavailable')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Request approval', exact: true })).toBeDisabled();
  expect(calls).toHaveLength(1);
});
test('isolated approval offsets and paused publication are explicit with no activation', async ({
  page,
}) => {
  const calls = await fixture(page);
  await generate(page);
  await approve(page);
  await page.getByRole('button', { name: 'Confirm publication' }).click();
  await expect(page.getByRole('dialog')).toContainText('Server payload hash');
  await page.getByRole('button', { name: 'Publish paused campaign' }).click();
  await expect(
    page.getByText('Publication confirmed. Activation is a separate action.'),
  ).toBeVisible();
  const writes = calls.filter((call) => call.path.endsWith('/publish'));
  expect(writes).toHaveLength(1);
  expect(writes[0]?.body).toBeNull();
  expect(writes[0]?.key).toBeTruthy();
  expect(calls.some((call) => call.path.endsWith('/resume'))).toBe(false);
});
test('unknown response observes available state and reload never creates another write', async ({
  page,
}) => {
  const calls = await fixture(page, 'unknown');
  await generate(page);
  await approve(page);
  await page.getByRole('button', { name: 'Confirm publication' }).click();
  await page.getByRole('button', { name: 'Publish paused campaign' }).click();
  await expect(page.getByText('The action outcome is unknown')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Confirm publication' })).toBeDisabled();
  await page.getByRole('button', { name: 'Refresh available status' }).click();
  await page.reload();
  await expect(page.getByText('Full proposal review unavailable')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Confirm publication' })).toBeDisabled();
  expect(calls.filter((call) => call.path.endsWith('/publish'))).toHaveLength(1);
});
test('pending execution is not reported as confirmed publication', async ({ page }) => {
  await fixture(page, 'pending');
  await generate(page);
  await approve(page);
  await page.getByRole('button', { name: 'Confirm publication' }).click();
  await page.getByRole('button', { name: 'Publish paused campaign' }).click();
  await expect(page.getByText('Publication is still pending')).toBeVisible();
  await expect(page.getByText('Publication is not confirmed.')).toBeVisible();
});
test('mobile chapters, context disclosure and exact review have no overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await fixture(page);
  await page.goto('/campaigns/new');
  await expect(page.getByText('Context at a glance')).toBeVisible();
  expect(
    await page
      .locator('.studio-context')
      .evaluate((element) => (element as HTMLDetailsElement).open),
  ).toBe(false);
  await generate(page);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({ path: 'docs/screenshots/f02-mobile-review-fixture.png', fullPage: true });
});

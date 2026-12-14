// Authorized isolated local verification only. Uses the backend's existing local CLI,
// never signs a browser identity or contacts a provider. No captured bearer in evidence.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const compose = [
  'compose',
  '--env-file',
  root + '/.docker-local/compose.env',
  '-f',
  root + '/docker-compose.local.yml',
];
const args = process.argv.slice(2);
if (!args.includes('--create-local-thread'))
  throw new Error(
    'This local check retains one thread and failed read-intent receipt; pass --create-local-thread deliberately',
  );
const output = resolve(root, 'frontend/docs/verification/f05-local-browser.json');
const frontend = 'http://127.0.0.1:5173',
  apiOrigin = 'http://127.0.0.1:8000';
let browser;
let stage = 'local identity setup';
const rows = [],
  errors = [];
let retainedThread, retainedOperation;
try {
  const token = (seller, user, role, admin = false) =>
    execFileSync(
      'docker',
      [
        ...compose,
        'exec',
        '-T',
        'app',
        'python',
        '-m',
        'marketing_ai.operations.local_identity',
        '--seller-id',
        seller,
        '--user-id',
        user,
        '--role',
        role,
        '--expires-in',
        '3600',
        ...(admin ? ['--platform-admin'] : []),
      ],
      { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] },
    ).trim();
  const sellerA = '22222222-2222-4222-8222-222222222222',
    sellerB = '33333333-3333-4333-8333-333333333333';
  const tokenA = token(sellerA, '11111111-1111-4111-8111-111111111111', 'ads_admin', true);
  const tokenB = token(sellerB, '99999999-9999-4999-8999-999999999999', 'ads_viewer');
  browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });

  page.on('pageerror', () => errors.push('Browser application exception'));
  page.on('response', async (response) => {
    const url = new URL(response.url());
    if (url.origin !== apiOrigin) return;
    const id = response.headers()['x-request-id'];
    rows.push({
      method: response.request().method(),
      path: url.pathname,
      status: response.status(),
      allowed_origin: response.headers()['access-control-allow-origin'] ?? null,
      ...(/^[0-9a-f-]{36}$/.test(id ?? '') ? { request_id: id } : {}),
    });
  });
  await page.addInitScript(
    ({ tokenA, tokenB, sellerA, sellerB }) => {
      let second = false;
      const listeners = new Set();
      window.marocAffiliateHost = {
        version: 1,
        getSession: async () => ({
          sellerId: second ? sellerB : sellerA,
          principalId: second
            ? '99999999-9999-4999-8999-999999999999'
            : '11111111-1111-4111-8111-111111111111',
          roles: [second ? 'ads_viewer' : 'ads_admin'],
          permissions: [],
          isPlatformAdmin: !second,
          displayName: 'LOCAL · isolated browser verification',
        }),
        getAccessToken: async () => (second ? tokenB : tokenA),
        subscribe: (fn) => {
          listeners.add(fn);
          return () => {
            listeners.delete(fn);
          };
        },
      };
      window.addEventListener('live-local:seller-b', () => {
        second = true;
        for (const listener of listeners) listener();
      });
    },
    { tokenA, tokenB, sellerA, sellerB },
  );
  stage = 'browser authenticated lists';
  await page.goto(frontend + '/dashboard');
  await page.getByRole('heading', { name: 'Your next move.' }).waitFor();
  const request = async (path, method = 'GET', body, key) =>
    page.evaluate(
      async ({ origin, path, method, body, key }) => {
        const token = await window.marocAffiliateHost.getAccessToken({
          signal: new AbortController().signal,
        });
        const response = await fetch(origin + path, {
          method,
          credentials: 'omit',
          headers: {
            Authorization: `Bearer ${token}`,
            ...(body ? { 'Content-Type': 'application/json' } : {}),
            ...(key ? { 'Idempotency-Key': key } : {}),
          },
          ...(body ? { body: JSON.stringify(body) } : {}),
        });
        return {
          status: response.status,
          content_type: response.headers.get('content-type'),
          allowed_origin: response.headers.get('access-control-allow-origin'),
          operation_id: response.headers.get('x-assistant-operation-id'),
          text: await response.text(),
        };
      },
      { origin: apiOrigin, path, method, body, key },
    );
  for (const path of [
    '/health/live',
    '/health/ready',
    '/api/v1/campaigns',
    '/api/v1/campaign-proposals',
    '/meta/connections',
    '/api/v1/notifications',
  ]) {
    const result = await request(path);
    assert.equal(result.status, 200);
  }
  stage = 'actual thread creation';
  const created = await request('/api/v1/assistant/threads', 'POST');
  assert.equal(created.status, 201);
  const thread = JSON.parse(created.text).thread_id;
  retainedThread = thread;
  stage = 'thread reload';
  await page.goto(frontend + '/assistant/' + thread);
  await page.getByRole('heading', { name: 'Thread ' + thread.slice(0, 8) }).waitFor();
  await page.reload();
  await page.getByRole('heading', { name: 'Thread ' + thread.slice(0, 8) }).waitFor();
  stage = 'missing campaign SSE and durable receipt';
  const absent = randomUUID();
  assert.equal((await request('/api/v1/campaigns/' + absent)).status, 404);
  const message = await request(
    '/api/v1/assistant/threads/' + thread + '/messages',
    'POST',
    {
      intent: 'explain_campaign',
      text: 'Inspect a missing campaign for local failure framing verification',
      campaign_id: absent,
    },
    randomUUID(),
  );
  assert.equal(message.status, 200);
  assert.match(message.content_type, /text\/event-stream/);
  assert.match(message.text, /RESOURCE_NOT_FOUND/);
  assert.match(message.text, /"status":"FAILED"/);
  assert.match(message.operation_id, /^[0-9a-f-]{36}$/);
  retainedOperation = message.operation_id;
  const durable = await request(
    '/api/v1/assistant/threads/' + thread + '/operations/' + message.operation_id,
  );
  assert.equal(durable.status, 200);
  assert.equal(JSON.parse(durable.text).status, 'FAILED');
  stage = 'actual notification and admin reads';
  await page.goto(frontend + '/notifications');
  await page.getByText(/notifications loaded in this page/).waitFor();
  await page.goto(frontend + '/admin');
  await page.getByLabel('Global Meta writes: disabled').waitFor();
  await page.screenshot({
    path: root + '/frontend/docs/screenshots/f05-local-admin-read.png',
    fullPage: true,
  });
  await page.goto(frontend + '/assistant/' + thread);
  await page.getByRole('heading', { name: 'Thread ' + thread.slice(0, 8) }).waitFor();
  await page.screenshot({
    path: root + '/frontend/docs/screenshots/f05-local-assistant-history.png',
    fullPage: true,
  });
  stage = 'isolated foreign-thread and denied-role reads';
  await page.evaluate(() => window.dispatchEvent(new Event('live-local:seller-b')));
  await page
    .getByRole('region', { name: 'Saved assistant transcript' })
    .getByRole('alert')
    .waitFor();
  assert.equal((await request('/api/v1/assistant/threads/' + thread)).status, 404);
  assert.equal((await request('/api/v1/admin/meta-write-control')).status, 403);
  stage = 'viewer preparation UI gate';
  await page.evaluate(() => {
    history.pushState(null, '', '/campaigns/new');
    window.dispatchEvent(new PopStateEvent('popstate'));
  });
  await page.getByRole('heading', { name: 'This space is restricted' }).waitFor();
  assert.deepEqual(errors, []);
  assert.ok(
    !rows.some(
      (row) =>
        ['PUT', 'DELETE'].includes(row.method) ||
        /publish|pause|resume|analyze|generate|decision/.test(row.path),
    ),
  );
  writeFileSync(
    output,
    JSON.stringify(
      {
        verified_at: new Date().toISOString(),
        track: 'Actual Docker frontend/backend; no API interception or campaign seeding',
        identity:
          'Two isolated short-lived local CLI identities through real verifier; session-only host bridge, not genuine platform login',
        result: 'PASS',
        retained_thread_id: thread,
        retained_operation_id: message.operation_id,
        observations: [
          'exact browser Origin admission',
          'actual authorized empty lists',
          'actual thread persistence and reload',
          'supported explain intent error SSE and durable FAILED receipt for verified missing campaign',
          'actual notifications/control reads; disabled stays disabled',
          'real viewer GET admin denied 403',
          'real existing foreign-thread read denied 404 after seller switch',
          'viewer preparation gate',
        ],
        rows,
        errors,
        limitations: [
          'Successful known-campaign explain/metrics remains BLOCKED: no authorized campaign',
          'Populated analytics/advice and provider-backed generation remain BLOCKED',
          'No real platform host-session acceptance, admin PUT, ad action or paid provider request',
        ],
      },
      null,
      2,
    ) + '\n',
  );
  console.log(
    'Actual local browser checks passed; isolated foreign-thread/role denials verified; successful campaign/provider paths remain blocked.',
  );
} catch (error) {
  writeFileSync(
    output,
    JSON.stringify(
      {
        result: 'FAIL',
        stage,
        error_type: error?.name ?? 'Unknown',
        retained_thread_id: retainedThread,
        retained_operation_id: retainedOperation,
        rows,
        errors,
      },
      null,
      2,
    ) + '\n',
  );
  console.error('Local browser stage: ' + stage);
  console.error(
    'Local browser verification did not complete. Check runtime/admission and sanitized evidence; credentials are not printed.',
  );
  process.exitCode = 1;
} finally {
  await browser?.close();
}

// Linux/Docker local or CI fixture only. No real provider, database or credentials.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { execFileSync } from 'node:child_process';
import { createHash, randomUUID } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import { chromium } from '@playwright/test';
const arg = (name) => {
  const i = process.argv.indexOf(name);
  return i < 0 ? undefined : process.argv[i + 1];
};
const image = arg('--image');
if (!image) throw new Error('Supply the separate static image');
const docker = (...args) =>
  execFileSync('docker', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
const name = `frontend-f05-smoke-${randomUUID()}`;
const gateway = docker(
  'network',
  'inspect',
  'bridge',
  '--format',
  '{{(index .IPAM.Config 0).Gateway}}',
);
const observed = [];
let release;
const completed = new Promise((resolve) => {
  release = resolve;
});
const server = createServer(async (req, res) => {
  const path = new URL(req.url, 'http://fixture.invalid').pathname;
  observed.push({
    path,
    method: req.method,
    origin_preserved: req.headers.origin === 'https://approved.fixture.local',
    bearer_preserved: req.headers.authorization === 'Bearer static-proxy-fixture',
    key_preserved: req.headers['idempotency-key'] === 'stable-fixture-key',
  });
  if (path.endsWith('/messages')) {
    res.writeHead(200, {
      'Content-Type': 'text/event-stream',
      'X-Assistant-Operation-ID': 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
    });
    res.write('event: status\ndata: {"status":"RUNNING"}\n\n');
    await completed;
    res.end('event: done\ndata: {"status":"COMPLETED"}\n\n');
    return;
  }
  const status = path.endsWith('/unavailable') ? 503 : path.endsWith('/absent') ? 404 : 200;
  res.writeHead(status, {
    'Content-Type': 'application/json',
    'X-Request-ID': '55555555-5555-4555-8555-555555555555',
  });
  res.end(JSON.stringify({ fixture: true, path }));
});
await new Promise((resolve) => server.listen(0, gateway, resolve));
const port = server.address().port;
const checks = [];
let browser;
try {
  docker(
    'run',
    '-d',
    '--name',
    name,
    '--read-only',
    '--tmpfs',
    '/tmp:rw,noexec,nosuid',
    '--cap-drop',
    'ALL',
    '--security-opt',
    'no-new-privileges:true',
    '--add-host',
    'host.docker.internal:host-gateway',
    '-p',
    '127.0.0.1::8080',
    '-e',
    `BACKEND_UPSTREAM=host.docker.internal:${port}`,
    '-e',
    'SSE_MAX_STREAM_DURATION_SECONDS=300',
    '-e',
    'PROXY_STREAM_TIMEOUT_SECONDS=360',
    image,
  );
  const bound = docker('port', name, '8080/tcp');
  const origin = `http://${bound}`;
  for (let attempts = 0; attempts < 100; attempts++) {
    try {
      if ((await fetch(`${origin}/_frontend/health`)).ok) break;
    } catch {
      /* startup */
    }
    if (attempts === 99) throw new Error('Static image did not become live');
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  const html = await fetch(`${origin}/assistant/known-thread`);
  assert.equal(html.status, 200);
  const body = await html.text();
  assert.match(body, /id="root"/);
  assert.equal(html.headers.get('cache-control'), 'no-store');
  assert.match(html.headers.get('content-security-policy'), /script-src 'self'/);
  assert.equal(html.headers.get('x-content-type-options'), 'nosniff');
  checks.push('UI deep links and document headers');
  for (const path of [
    '/api/v1/campaigns',
    '/meta/connections',
    '/health/ready',
    '/openapi.json',
    '/api/v1/unavailable',
    '/api/v1/absent',
  ]) {
    const response = await fetch(`${origin}${path}`);
    const data = await response.json();
    assert.equal(data.path, path);
    assert.equal(
      response.status,
      path.endsWith('/unavailable') ? 503 : path.endsWith('/absent') ? 404 : 200,
    );
  }
  checks.push('API, Meta and health routes/errors never fall back to SPA');
  assert.equal((await fetch(`${origin}/assets/missing.js`)).status, 404);
  assert.equal((await fetch(`${origin}/not-a-ui-route`)).status, 404);
  assert.equal((await fetch(`${origin}/.env`)).status, 404);
  const manifestResponse = await fetch(`${origin}/artifact-manifest.json`);
  assert.equal(manifestResponse.headers.get('cache-control'), 'no-store');
  const manifest = await manifestResponse.json();
  for (const entry of manifest.files) {
    const response = await fetch(`${origin}/${entry.path}`);
    assert.equal(response.status, 200);
    const buffer = Buffer.from(await response.arrayBuffer());
    assert.equal(createHash('sha256').update(buffer).digest('hex'), entry.sha256);
    if (entry.path.startsWith('assets/'))
      assert.match(response.headers.get('cache-control'), /immutable/);
  }
  checks.push(
    'All served bytes match manifest; hashed assets immutable; missing assets/config absent',
  );
  const stream = await fetch(`${origin}/api/v1/assistant/threads/fixture/messages`, {
    method: 'POST',
    headers: {
      Authorization: 'Bearer static-proxy-fixture',
      Origin: 'https://approved.fixture.local',
      'Idempotency-Key': 'stable-fixture-key',
      'Content-Type': 'application/json',
    },
    body: '{"fixture":true}',
    signal: AbortSignal.timeout(20_000),
  });
  const reader = stream.body.getReader();
  const first = await reader.read();
  assert.match(new TextDecoder().decode(first.value), /RUNNING/);
  assert.ok(!new TextDecoder().decode(first.value).includes('COMPLETED'));
  release();
  let tail = '';
  while (true) {
    const chunk = await reader.read();
    if (chunk.done) break;
    tail += new TextDecoder().decode(chunk.value);
  }
  assert.match(tail, /COMPLETED/);
  const message = observed.find((r) => r.path.endsWith('/messages'));
  assert.ok(message.origin_preserved && message.bearer_preserved && message.key_preserved);
  checks.push('SSE first frame arrives before upstream completion; Origin/bearer/key preserved');
  browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage();
  const violations = [];
  await page.exposeFunction('captureCsp', (value) => violations.push(value));
  await page.addInitScript(() =>
    document.addEventListener('securitypolicyviolation', (event) => {
      void window.captureCsp({
        directive: event.violatedDirective,
        blocked: event.blockedURI,
        source: event.sourceFile,
        line: event.lineNumber,
      });
    }),
  );
  await page.goto(`${origin}/dashboard`);
  await page.getByRole('heading', { name: 'Your next move.' }).waitFor();
  if (violations.length) console.log(JSON.stringify({ csp_observation: violations }));
  assert.deepEqual(violations, []);
  checks.push('Actual static document boots in Chrome without observed CSP violations');
  assert.equal(docker('inspect', name, '--format', '{{.Config.User}}'), '101:101');
  const fs = docker(
    'exec',
    name,
    'sh',
    '-c',
    'test ! -e /usr/share/nginx/html/tests && test ! -e /app && echo clean',
  );
  assert.equal(fs, 'clean');
  checks.push('Nonroot readonly runtime excludes application source/test harness');
  const result = {
    verified_at: new Date().toISOString(),
    result: 'PASS',
    track:
      'Actual Docker static host and synthetic read/SSE proxy fixture, not real business integration',
    image_id: docker('image', 'inspect', image, '--format', '{{.Id}}'),
    source_sha: manifest.source_sha,
    manifest_sha256: createHash('sha256')
      .update(JSON.stringify(manifest, null, 2) + '\n')
      .digest('hex'),
    checks,
  };
  if (arg('--output')) writeFileSync(arg('--output'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify(result, null, 2));
} finally {
  release();
  await browser?.close();
  try {
    docker('rm', '-f', name);
  } catch {
    /* only our isolated container */
  }
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
}

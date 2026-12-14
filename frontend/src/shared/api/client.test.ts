import { z } from 'zod';
import { http, HttpResponse } from 'msw';
import { ApiClient, apiOrigin, safeJson, transportPolicy } from './client';
import { ApiError, readRetry } from './errors';
import { IdentityStore } from '../../features/auth/store';
import { requestId, session, testHost } from '../../test/fixtures';
import { server } from '../../test/server';
async function ready() {
  const identity = new IdentityStore(testHost());
  await identity.reload();
  return { identity, api: new ApiClient(identity, 'http://api.local') };
}
it('sends bearer to the configured origin with cookies omitted and safe IDs', async () => {
  const { api } = await ready();
  let received: Request | undefined;
  server.use(
    http.get('http://api.local/probe', ({ request }) => {
      received = request;
      return HttpResponse.json({ ok: true });
    }),
  );
  expect(await api.request('/probe', { schema: z.object({ ok: z.boolean() }) })).toEqual({
    ok: true,
  });
  expect(received?.headers.get('Authorization')).toContain('Bearer fixture-bearer');
  expect(received?.credentials).toBe('omit');
  expect(received?.headers.get('X-Request-ID')).toMatch(/^[0-9a-f-]{36}$/);
});
it('accepts 204 without parsing an empty JSON body', async () => {
  const { api } = await ready();
  server.use(http.delete('http://api.local/probe', () => new HttpResponse(null, { status: 204 })));
  await expect(
    api.request('/probe', { method: 'DELETE', schema: z.undefined() }),
  ).resolves.toBeUndefined();
});
it('expires identity for a canonical 401 and only displays a safe error', async () => {
  const { api, identity } = await ready();
  server.use(
    http.get('http://api.local/probe', () =>
      HttpResponse.json(
        {
          error: {
            code: 'UNAUTHENTICATED',
            message: 'never echo this arbitrary text',
            details: [],
          },
          request_id: requestId,
        },
        { status: 401 },
      ),
    ),
  );
  await expect(api.request('/probe', { schema: z.unknown() })).rejects.toMatchObject({
    code: 'UNAUTHENTICATED',
    requestId,
  });
  expect(identity.getSnapshot().phase).toBe('signed-out');
});
it('does not invent field paths from broad validation details', async () => {
  const { api } = await ready();
  server.use(
    http.get('http://api.local/probe', () =>
      HttpResponse.json(
        {
          error: {
            code: 'VALIDATION_FAILED',
            message: 'Invalid',
            details: [{ location: 'body', reason: 'invalid' }],
          },
          request_id: requestId,
        },
        { status: 422 },
      ),
    ),
  );
  await expect(api.request('/probe', { schema: z.unknown() })).rejects.toMatchObject({
    details: [{ location: 'body', reason: 'invalid' }],
  });
});
it('keeps a non-JSON proxy error out of the UI', async () => {
  const { api } = await ready();
  server.use(
    http.get(
      'http://api.local/probe',
      () => new HttpResponse('<html>provider-secret</html>', { status: 502 }),
    ),
  );
  await expect(api.request('/probe', { schema: z.unknown() })).rejects.toMatchObject({
    code: 'HTTP_ERROR',
    status: 502,
  });
});
it('rejects a late seller-A response even if the fetch implementation ignores abort', async () => {
  const { identity } = await ready();
  let resolve!: (response: Response) => void;
  const fake = vi.fn<typeof fetch>(
    () =>
      new Promise<Response>((r) => {
        resolve = r;
      }),
  );
  const api = new ApiClient(identity, 'http://api.local', fake);
  const pending = api.request('/probe', { schema: z.object({ seller: z.string() }) });
  await vi.waitFor(() => expect(fake).toHaveBeenCalledOnce());
  identity.clear();
  resolve(Response.json({ seller: 'A' }));
  await expect(pending).rejects.toMatchObject({ code: 'CANCELLED' });
});
it('bounds a request that never returns without retrying it', async () => {
  vi.useFakeTimers();
  try {
    const { identity } = await ready();
    const fake = vi.fn<typeof fetch>(
      (_url, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () =>
            reject(new DOMException('stopped', 'AbortError')),
          );
        }),
    );
    const api = new ApiClient(identity, 'http://api.local', fake);
    const pending = api.request('/probe', { method: 'DELETE', schema: z.undefined() });
    const assertion = expect(pending).rejects.toMatchObject({ code: 'TIMEOUT' });
    await vi.advanceTimersByTimeAsync(transportPolicy.deadlineMs + 1);
    await assertion;
    expect(fake).toHaveBeenCalledOnce();
  } finally {
    vi.useRealTimers();
  }
});
it('rejects cross-origin paths before requesting bearer material', async () => {
  const { api } = await ready();
  await expect(api.request('//untrusted.example', { schema: z.unknown() })).rejects.toMatchObject({
    code: 'INVALID_REQUEST',
  });
});
it('rejects unsafe integers instead of rounding financial input', () => {
  expect(() => safeJson('{"amount":9007199254740993}')).toThrow('Unsafe JSON number');
});
it('limits retries to eligible reads, never rate/conflict/auth/kill-switch errors', () => {
  expect(readRetry(0, new ApiError('DEPENDENCY_UNAVAILABLE', 503))).toBe(true);
  expect(readRetry(1, new ApiError('DEPENDENCY_UNAVAILABLE', 503))).toBe(false);
  for (const code of [
    'RATE_LIMITED',
    'STATE_CONFLICT',
    'FORBIDDEN',
    'UNAUTHENTICATED',
    'META_WRITES_DISABLED',
  ])
    expect(readRetry(0, new ApiError(code))).toBe(false);
});
it('rejects credentials, paths and non-loopback HTTP in public API origins', () => {
  for (const origin of [
    'https://user:pass@example.com',
    'https://example.com/path',
    'http://example.com',
    'https://example.com?secret=1',
  ])
    expect(() => apiOrigin(origin)).toThrow();
  expect(apiOrigin('http://127.0.0.1:8000')).toBe('http://127.0.0.1:8000');
});
it('rejects requests with no authenticated host session', async () => {
  const api = new ApiClient(new IdentityStore(), 'http://api.local');
  await expect(api.request('/probe', { schema: z.unknown() })).rejects.toMatchObject({
    code: 'UNAUTHENTICATED',
  });
});
it('keeps a bearer acquisition failure from exposing its original error', async () => {
  const host = testHost(session());
  host.getAccessToken = async () => {
    throw new Error('token-secret');
  };
  const identity = new IdentityStore(host);
  await identity.reload();
  const api = new ApiClient(identity, 'http://api.local');
  await expect(api.request('/probe', { schema: z.unknown() })).rejects.toMatchObject({
    code: 'NETWORK_ERROR',
  });
});

it('bounds a host token lookup that ignores its abort signal', async () => {
  vi.useFakeTimers();
  try {
    const host = testHost();
    host.getAccessToken = () => new Promise(() => {});
    const identity = new IdentityStore(host);
    await identity.reload();
    const fake = vi.fn<typeof fetch>();
    const api = new ApiClient(identity, 'http://api.local', fake);
    const pending = api.request('/probe', { schema: z.unknown() });
    const assertion = expect(pending).rejects.toMatchObject({ code: 'TIMEOUT' });
    await vi.advanceTimersByTimeAsync(transportPolicy.deadlineMs + 1);
    await assertion;
    expect(fake).not.toHaveBeenCalled();
  } finally {
    vi.useRealTimers();
  }
});
it('redacts a browser CORS/network failure without guessing an authentication error', async () => {
  const { identity } = await ready();
  const fake = vi.fn<typeof fetch>(async () => {
    throw new TypeError('Failed to fetch');
  });
  const api = new ApiClient(identity, 'https://api.example.invalid', fake);
  await expect(api.request('/probe', { schema: z.unknown() })).rejects.toMatchObject({
    code: 'NETWORK_ERROR',
  });
  expect(identity.getSnapshot().phase).toBe('authenticated');
});

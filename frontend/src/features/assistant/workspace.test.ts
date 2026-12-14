import { expect, it, vi } from 'vitest';
import { IdentityStore } from '../auth/store';
import { ApiClient } from '../../shared/api/client';
import { AssistantApi } from './api';
import { AssistantWorkspace } from './workspace';
import { assistantTransport } from './policy';
import {
  frame,
  stream,
  receipt,
  bodies,
  operationId,
  threadId,
  thread,
  result,
} from '../../test/assistantData';
import { session, testHost } from '../../test/fixtures';
import type { Intent } from './contracts';
interface Call {
  path: string;
  init?: RequestInit;
}
async function setup(
  respond: (path: string, init?: RequestInit) => Response | Promise<Response>,
  generation = false,
  roles: ('ads_manager' | 'ads_viewer')[] = ['ads_manager'],
) {
  const host = testHost(session({ roles })),
    identity = new IdentityStore(host);
  await identity.reload();
  const calls: Call[] = [];
  const fetcher = vi.fn<typeof fetch>(async (input, init) => {
    const path = new URL(String(input)).pathname;
    calls.push({ path, init });
    return respond(path, init);
  });
  const api = new ApiClient(identity, 'http://api.local', fetcher);
  const workspace = new AssistantWorkspace(identity, new AssistantApi(api), {
    generation,
    publication: false,
  });
  workspace.enter(threadId);
  return { workspace, identity, host, calls, fetcher };
}
function sse(raw: string, header = true) {
  return new Response(raw, {
    headers: {
      'Content-Type': 'text/event-stream; charset=utf-8',
      ...(header ? { 'X-Assistant-Operation-ID': operationId } : {}),
    },
  });
}
it('creates a real-contract thread with no JSON body and remembers only its returned ID', async () => {
  const { workspace, calls } = await setup(() => Response.json(thread));
  const [a, b] = await Promise.all([workspace.create(), workspace.create()]);
  expect(a.thread_id).toBe(b.thread_id);
  expect(calls).toHaveLength(1);
  expect(calls[0]?.init?.method).toBe('POST');
  expect(calls[0]?.init?.body).toBeUndefined();
  expect(workspace.getSnapshot().recents).toEqual([threadId]);
});
it.each(Object.keys(bodies) as Intent[])(
  'sends the exact %s body once with bearer/Accept and a stable key',
  async (intent) => {
    const { workspace, calls } = await setup(() => sse(stream(intent)), true);
    const pending = workspace.send(threadId, bodies[intent]);
    expect(() => workspace.send(threadId, bodies[intent])).toThrow();
    await pending;
    const attempt = workspace.getSnapshot().attempts.get(threadId)!;
    expect(attempt.phase).toBe('completed');
    expect(attempt.result).toBeDefined();
    expect(calls).toHaveLength(1);
    expect(JSON.parse(String(calls[0]?.init?.body))).toEqual(bodies[intent]);
    const headers = new Headers(calls[0]?.init?.headers);
    expect(headers.get('Accept')).toBe('text/event-stream');
    expect(headers.get('Authorization')).toContain('Bearer fixture-bearer');
    expect(headers.get('Idempotency-Key')).toBe(attempt.reference);
    expect(calls.some((call) => /publish|approval|pause|resume/.test(call.path))).toBe(false);
  },
);
it('denies generation for viewers and keeps production paid readiness closed', async () => {
  const viewer = await setup(() => sse(stream('start_proposal')), true, ['ads_viewer']);
  expect(() => viewer.workspace.send(threadId, bodies.start_proposal)).toThrow();
  expect(viewer.calls).toHaveLength(0);
  const gated = await setup(() => sse(stream('start_proposal')));
  expect(() => gated.workspace.send(threadId, bodies.start_proposal)).toThrow();
  expect(gated.calls).toHaveLength(0);
});
it.each(['header-only', 'running-done', 'eof', 'malformed', 'wrong-content-type'])(
  'recovers committed %s through a durable GET, never another POST',
  async (mode) => {
    const { workspace, calls } = await setup((path) => {
      if (path.includes('/operations/')) return Response.json(receipt('explain_campaign'));
      if (mode === 'header-only') return sse('');
      if (mode === 'running-done')
        return sse(
          frame('status', { status: 'RUNNING' }) +
            frame('done', { status: 'RUNNING', poll_required: true }, 1),
        );
      if (mode === 'eof') return sse(frame('status', { status: 'RUNNING' }));
      if (mode === 'malformed') return sse(frame('token', { text: 'unsupported' }));
      return new Response('{}', {
        headers: { 'Content-Type': 'application/json', 'X-Assistant-Operation-ID': operationId },
      });
    });
    await workspace.send(threadId, bodies.explain_campaign);
    expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('completed');
    expect(calls.filter((call) => call.init?.method === 'POST')).toHaveLength(1);
    expect(calls.filter((call) => call.path.includes('/operations/'))).toHaveLength(1);
  },
);
it('keeps missing-reference EOF unknown and explicit replay preserves its immutable body/key', async () => {
  let attempts = 0;
  const { workspace, calls } = await setup(() =>
    ++attempts === 1 ? sse('', false) : sse(stream('explain_campaign')),
  );
  await workspace.send(threadId, bodies.explain_campaign);
  expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('unknown');
  expect(() => workspace.send(threadId, bodies.explain_campaign)).toThrow();
  expect(calls).toHaveLength(1);
  await workspace.replay(threadId);
  expect(calls).toHaveLength(2);
  expect(calls[1]?.init?.body).toBe(calls[0]?.init?.body);
  expect(new Headers(calls[1]?.init?.headers).get('Idempotency-Key')).toBe(
    new Headers(calls[0]?.init?.headers).get('Idempotency-Key'),
  );
});
it('stop listening aborts transport and recovers committed work, not a cancellation endpoint', async () => {
  const body = new ReadableStream<Uint8Array>({ start() {} });
  const { workspace, calls } = await setup((path) =>
    path.includes('/operations/')
      ? Response.json(receipt('explain_campaign'))
      : new Response(body, {
          headers: { 'Content-Type': 'text/event-stream', 'X-Assistant-Operation-ID': operationId },
        }),
  );
  const pending = workspace.send(threadId, bodies.explain_campaign);
  await vi.waitFor(() =>
    expect(workspace.getSnapshot().attempts.get(threadId)?.operationId).toBe(operationId),
  );
  workspace.stopListening(threadId);
  await pending;
  expect(calls).toHaveLength(2);
  expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('completed');
  expect(calls.some((call) => /cancel|stop/.test(call.path))).toBe(false);
});
it('bounds an ignored-abort stream and performs status recovery after timeout', async () => {
  vi.useFakeTimers();
  try {
    const { workspace, calls } = await setup((path) =>
      path.includes('/operations/')
        ? Response.json(receipt('explain_campaign'))
        : new Response(new ReadableStream({ start() {} }), {
            headers: {
              'Content-Type': 'text/event-stream',
              'X-Assistant-Operation-ID': operationId,
            },
          }),
    );
    const pending = workspace.send(threadId, bodies.explain_campaign);
    await vi.advanceTimersByTimeAsync(assistantTransport.deadlineMs + 1);
    await pending;
    expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('completed');
    expect(calls).toHaveLength(2);
  } finally {
    vi.useRealTimers();
  }
});
it('handles the canonical error envelope and an actual failed operation', async () => {
  const raw =
    frame('status', { status: 'RUNNING' }) +
    frame(
      'error',
      {
        error: { code: 'RESOURCE_NOT_FOUND', message: 'arbitrary secret', details: [] },
        request_id: '55555555-5555-4555-8555-555555555555',
      },
      1,
    ) +
    frame('done', { status: 'FAILED', poll_required: false }, 2);
  const { workspace } = await setup(() => sse(raw));
  await workspace.send(threadId, bodies.explain_campaign);
  const attempt = workspace.getSnapshot().attempts.get(threadId)!;
  expect(attempt.phase).toBe('failed');
  expect(attempt.error?.code).toBe('RESOURCE_NOT_FOUND');
  expect(attempt.error?.message).not.toContain('secret');
});
it('reports a pre-admission permission error without parsing it as SSE', async () => {
  const { workspace, calls } = await setup(() =>
    Response.json(
      {
        error: { code: 'FORBIDDEN', message: 'never expose', details: [] },
        request_id: '55555555-5555-4555-8555-555555555555',
      },
      { status: 403 },
    ),
  );
  await workspace.send(threadId, bodies.explain_campaign);
  expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('failed');
  expect(calls).toHaveLength(1);
});
it('keeps RUNNING durable receipts pending and pauses automatic checks after an error', async () => {
  const { workspace } = await setup((path) =>
    path.includes('/operations/') ? Response.json(receipt('explain_campaign', 'RUNNING')) : sse(''),
  );
  await workspace.send(threadId, bodies.explain_campaign);
  expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('pending');
});
it('clears recents, results and subscriptions on seller change and suppresses late chunks', async () => {
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  const { workspace, identity } = await setup(
    () =>
      new Response(
        new ReadableStream<Uint8Array>({
          start(value) {
            controller = value;
          },
        }),
        {
          headers: { 'Content-Type': 'text/event-stream', 'X-Assistant-Operation-ID': operationId },
        },
      ),
  );
  workspace.remember(threadId);
  const unsubscribe = identity.subscribe(() => workspace.clear());
  const pending = workspace.send(threadId, bodies.explain_campaign);
  await vi.waitFor(() =>
    expect(workspace.getSnapshot().attempts.get(threadId)?.operationId).toBe(operationId),
  );
  identity.clear();
  try {
    controller.enqueue(new TextEncoder().encode(stream('explain_campaign')));
  } catch {
    /* Transport already closed. */
  }
  await pending;
  unsubscribe();
  expect(workspace.getSnapshot().attempts.size).toBe(0);
  expect(workspace.getSnapshot().recents).toEqual([]);
});
it('unmount stops the subscription without automatically polling background work', async () => {
  const { workspace, calls } = await setup(
    () =>
      new Response(new ReadableStream({ start() {} }), {
        headers: { 'Content-Type': 'text/event-stream', 'X-Assistant-Operation-ID': operationId },
      }),
  );
  const pending = workspace.send(threadId, bodies.explain_campaign);
  await vi.waitFor(() =>
    expect(workspace.getSnapshot().attempts.get(threadId)?.operationId).toBe(operationId),
  );
  workspace.leave(threadId);
  await pending;
  expect(calls).toHaveLength(1);
  expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('pending');
});
it('does not admit a malformed nested result as completion', async () => {
  const { workspace } = await setup((path) =>
    path.includes('/operations/')
      ? Response.json({
          ...receipt('explain_campaign'),
          result: { ...result('explain_campaign'), data: { impossible: true } },
        })
      : sse(frame('text', { ...result('explain_campaign'), data: { impossible: true } }, 1)),
  );
  await workspace.send(threadId, bodies.explain_campaign);
  expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('pending');
  expect(workspace.getSnapshot().attempts.get(threadId)?.recoveryError?.code).toBe(
    'INVALID_RESPONSE',
  );
});

it('pauses automatic recovery on a shared-admission 429 and permits only an explicit later check', async () => {
  const { workspace, calls } = await setup((path) =>
    path.includes('/operations/')
      ? Response.json(
          {
            error: { code: 'RATE_LIMITED', message: 'Wait', details: [] },
            request_id: '55555555-5555-4555-8555-555555555555',
          },
          { status: 429 },
        )
      : sse(''),
  );
  await workspace.send(threadId, bodies.explain_campaign);
  expect(workspace.getSnapshot().attempts.get(threadId)?.recoveryError?.code).toBe('RATE_LIMITED');
  expect(() => workspace.recover(threadId, true)).toThrow();
  expect(calls).toHaveLength(2);
});
it('rejects a mismatched durable operation instead of attaching another receipt', async () => {
  const { workspace } = await setup((path) =>
    path.includes('/operations/')
      ? Response.json({
          ...receipt('explain_campaign'),
          thread_id: 'abababab-abab-4bab-8bab-abababababab',
        })
      : sse(''),
  );
  await workspace.send(threadId, bodies.explain_campaign);
  expect(workspace.getSnapshot().attempts.get(threadId)?.phase).toBe('pending');
  expect(workspace.getSnapshot().attempts.get(threadId)?.recoveryError?.code).toBe(
    'INVALID_RESPONSE',
  );
});

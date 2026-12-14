import { z } from './validation-policy';
import type { IdentityStore } from '../../features/auth/store';
import { ApiError, errorEnvelope } from './errors';

export const transportPolicy = { deadlineMs: 15_000, readRetryDelayMs: 1_000 } as const;
export function apiOrigin(raw: string | undefined) {
  const url = new URL(raw?.trim() || window.location.origin);
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
  if (
    (url.protocol !== 'https:' && !(local && url.protocol === 'http:')) ||
    url.username ||
    url.password ||
    url.search ||
    url.hash ||
    url.pathname !== '/'
  ) {
    throw new Error('Configure a credential-free API origin. HTTP is supported only on loopback.');
  }
  return url.origin;
}
export function safeJson(raw: string): unknown {
  return JSON.parse(raw, (_key: string, value: unknown) => {
    if (
      typeof value === 'number' &&
      (!Number.isFinite(value) || (Number.isInteger(value) && !Number.isSafeInteger(value)))
    ) {
      throw new Error('Unsafe JSON number');
    }
    return value;
  }) as unknown;
}
interface RequestOptions<T> {
  schema: z.ZodType<T>;
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  body?: unknown;
  signal?: AbortSignal;
  authenticated?: boolean;
  idempotencyKey?: string;
  deadlineMs?: number;
}
export interface StreamOptions {
  body: unknown;
  idempotencyKey: string;
  signal?: AbortSignal;
  deadlineMs: number;
  onHeaders(headers: Headers): void;
  onChunk(chunk: Uint8Array): void;
  onEnd(): void;
}
export class ApiClient {
  private controllers = new Set<AbortController>();
  constructor(
    readonly identity: IdentityStore,
    readonly origin: string,
    private fetcher: typeof fetch = (...args) => fetch(...args),
  ) {}
  abortAll() {
    for (const controller of this.controllers) controller.abort();
  }
  async request<T>(path: string, options: RequestOptions<T>): Promise<T> {
    return (await this.requestResponse(path, options)).data;
  }
  async requestResponse<T>(
    path: string,
    options: RequestOptions<T>,
  ): Promise<{ data: T; status: number; requestId?: string }> {
    return this.execute(path, options);
  }
  async stream(path: string, options: StreamOptions): Promise<void> {
    await this.execute(
      path,
      {
        schema: z.undefined(),
        method: 'POST',
        body: options.body,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        deadlineMs: options.deadlineMs,
      },
      options,
    );
  }
  private async execute<T>(
    path: string,
    options: RequestOptions<T>,
    stream?: StreamOptions,
  ): Promise<{ data: T; status: number; requestId?: string }> {
    if (
      !path.startsWith('/') ||
      path.startsWith('//') ||
      path.includes('#') ||
      new URL(path, this.origin).origin !== this.origin
    ) {
      throw new ApiError('INVALID_REQUEST');
    }
    if (options.idempotencyKey && !z.string().uuid().safeParse(options.idempotencyKey).success)
      throw new ApiError('INVALID_REQUEST');
    const authenticated = options.authenticated !== false;
    const epoch = this.identity.getSnapshot().epoch;
    if (authenticated && !this.identity.isCurrent(epoch))
      throw new ApiError('UNAUTHENTICATED', 401);
    const controller = new AbortController();
    this.controllers.add(controller);
    const abort = () => controller.abort();
    options.signal?.addEventListener('abort', abort, { once: true });
    if (options.signal?.aborted) controller.abort();
    let timedOut = false;
    const timeout = window.setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, options.deadlineMs ?? transportPolicy.deadlineMs);
    const ensureCurrent = () => {
      if (controller.signal.aborted || (authenticated && !this.identity.isCurrent(epoch)))
        throw new ApiError(timedOut ? 'TIMEOUT' : 'CANCELLED');
    };
    // Enforce the same deadline even if a host adapter or transport ignores abort.
    const bounded = <V>(operation: () => Promise<V>): Promise<V> =>
      new Promise((resolve, reject) => {
        const onAbort = () => reject(new ApiError(timedOut ? 'TIMEOUT' : 'CANCELLED'));
        if (controller.signal.aborted) {
          onAbort();
          return;
        }
        controller.signal.addEventListener('abort', onAbort, { once: true });
        operation()
          .then(resolve, reject)
          .finally(() => controller.signal.removeEventListener('abort', onAbort));
      });
    try {
      const requestId = crypto.randomUUID();
      const headers = new Headers({
        Accept: stream ? 'text/event-stream' : 'application/json',
        'X-Request-ID': requestId,
        'X-Correlation-ID': requestId,
      });
      if (options.body !== undefined) headers.set('Content-Type', 'application/json');
      if (options.idempotencyKey) headers.set('Idempotency-Key', options.idempotencyKey);
      if (authenticated) {
        const token = await bounded(async () =>
          this.identity.host?.getAccessToken({ signal: controller.signal }),
        );
        ensureCurrent();
        if (!token || !token.trim() || /[\r\n]/.test(token)) {
          this.identity.expire(epoch);
          throw new ApiError('UNAUTHENTICATED', 401);
        }
        headers.set('Authorization', `Bearer ${token}`);
      }
      ensureCurrent();
      const response = await bounded(() =>
        this.fetcher(new URL(path, this.origin), {
          method: options.method ?? 'GET',
          headers,
          credentials: 'omit',
          cache: 'no-store',
          signal: controller.signal,
          redirect: 'error',
          ...(options.body === undefined ? {} : { body: JSON.stringify(options.body) }),
        }),
      );
      ensureCurrent();
      const safeId = z.string().uuid().safeParse(response.headers.get('X-Request-ID'));
      const responseId = safeId.success ? safeId.data : undefined;
      if (stream) stream.onHeaders(response.headers);
      if (stream && response.ok) {
        if (
          response.headers.get('Content-Type')?.split(';')[0]?.trim().toLowerCase() !==
            'text/event-stream' ||
          !response.body
        )
          throw new ApiError('INVALID_RESPONSE', response.status, responseId);
        const reader = response.body.getReader();
        try {
          while (true) {
            const chunk = await bounded(() => reader.read());
            ensureCurrent();
            if (chunk.done) break;
            stream.onChunk(chunk.value);
          }
          ensureCurrent();
          stream.onEnd();
          return {
            data: options.schema.parse(undefined),
            status: response.status,
            requestId: responseId,
          };
        } finally {
          void reader.cancel().catch(() => {});
          reader.releaseLock();
        }
      }
      if (response.status === 204 && response.ok)
        return { data: options.schema.parse(undefined), status: 204, requestId: responseId };
      const raw = await bounded(() => response.text());
      ensureCurrent();
      let payload: unknown;
      try {
        payload = safeJson(raw);
      } catch {
        if (response.status === 401 && authenticated) this.identity.expire(epoch);
        throw new ApiError(
          response.ok
            ? 'INVALID_RESPONSE'
            : response.status === 401
              ? 'UNAUTHENTICATED'
              : response.status === 403
                ? 'FORBIDDEN'
                : 'HTTP_ERROR',
          response.status,
          responseId,
        );
      }
      if (!response.ok) {
        const parsed = errorEnvelope.safeParse(payload);
        if (response.status === 401 && authenticated) this.identity.expire(epoch);
        throw parsed.success
          ? new ApiError(
              parsed.data.error.code,
              response.status,
              parsed.data.request_id,
              parsed.data.error.details,
            )
          : new ApiError(
              response.status === 401
                ? 'UNAUTHENTICATED'
                : response.status === 403
                  ? 'FORBIDDEN'
                  : 'HTTP_ERROR',
              response.status,
              responseId,
            );
      }
      const parsed = options.schema.safeParse(payload);
      if (!parsed.success) throw new ApiError('INVALID_RESPONSE', response.status, responseId);
      return { data: parsed.data, status: response.status, requestId: responseId };
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (controller.signal.aborted || (authenticated && !this.identity.isCurrent(epoch)))
        throw new ApiError(timedOut ? 'TIMEOUT' : 'CANCELLED');
      throw new ApiError('NETWORK_ERROR');
    } finally {
      window.clearTimeout(timeout);
      options.signal?.removeEventListener('abort', abort);
      this.controllers.delete(controller);
    }
  }
}

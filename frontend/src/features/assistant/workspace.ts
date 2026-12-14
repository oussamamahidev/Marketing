import type { IdentityStore } from '../auth/store';
import type { ProposalReadiness } from '../proposals/workspace';
import { uuid } from '../../shared/api/schemas';
import { ApiError } from '../../shared/api/errors';
import { AssistantApi } from './api';
import {
  decodeFrame,
  decodeResult,
  messageBody,
  type AssistantOperation,
  type DecodedResult,
  type MessageBody,
  type ThreadView,
} from './contracts';
import { assistantTransport } from './policy';
import { SseParser } from './sse';
export interface Attempt {
  threadId: string;
  reference: string;
  input: MessageBody;
  operationId?: string;
  phase: 'working' | 'pending' | 'unknown' | 'completed' | 'failed';
  listening: boolean;
  result?: DecodedResult;
  display?: string;
  error?: ApiError;
  recoveryError?: ApiError;
  polls: number;
}
interface Snapshot {
  recents: readonly string[];
  attempts: ReadonlyMap<string, Attempt>;
}
function immutableInput(input: MessageBody): MessageBody {
  const copy = messageBody.parse(JSON.parse(JSON.stringify(input)));
  if (copy.intent === 'start_proposal') {
    Object.freeze(copy.proposal.locations);
    Object.freeze(copy.proposal);
  }
  return Object.freeze(copy);
}
export class AssistantWorkspace {
  private snapshot: Snapshot = { recents: [], attempts: new Map() };
  private listeners = new Set<() => void>();
  private streams = new Map<string, AbortController>();
  private recoveries = new Map<string, Promise<AssistantOperation>>();
  private creation?: Promise<{ thread_id: string; created_at: string; expires_at: string }>;
  private active?: string;
  constructor(
    readonly identity: IdentityStore,
    readonly api: AssistantApi,
    readonly readiness: Readonly<ProposalReadiness>,
  ) {}
  getSnapshot = () => this.snapshot;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  private publish(snapshot: Snapshot) {
    this.snapshot = snapshot;
    for (const listener of this.listeners) listener();
  }
  private put(thread: string, attempt: Attempt) {
    const attempts = new Map(this.snapshot.attempts);
    attempts.set(thread, attempt);
    this.publish({ ...this.snapshot, attempts });
  }
  private update(thread: string, patch: Partial<Attempt>) {
    const current = this.snapshot.attempts.get(thread);
    if (current) this.put(thread, { ...current, ...patch });
  }
  remember(id: string) {
    uuid.parse(id);
    this.publish({
      ...this.snapshot,
      recents: [id, ...this.snapshot.recents.filter((item) => item !== id)].slice(
        0,
        assistantTransport.maxLocalRecents,
      ),
    });
  }
  enter(thread: string) {
    this.active = thread;
  }
  leave(thread: string) {
    if (this.active === thread) this.active = undefined;
    this.stopListening(thread);
  }
  clear() {
    this.active = undefined;
    for (const controller of this.streams.values()) controller.abort();
    this.streams.clear();
    this.recoveries.clear();
    this.creation = undefined;
    this.publish({ recents: [], attempts: new Map() });
  }
  create() {
    if (!this.identity.has('ads.read')) throw new ApiError('FORBIDDEN', 403);
    if (this.creation) return this.creation;
    const epoch = this.identity.getSnapshot().epoch;
    const pending = this.api
      .create()
      .then((thread) => {
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        this.remember(thread.thread_id);
        return thread;
      })
      .finally(() => {
        if (this.creation === pending) this.creation = undefined;
      });
    this.creation = pending;
    return pending;
  }
  send(thread: string, body: MessageBody) {
    uuid.parse(thread);
    this.authorize(body);
    const prior = this.snapshot.attempts.get(thread);
    if (prior && (prior.listening || ['working', 'pending', 'unknown'].includes(prior.phase)))
      throw new ApiError('STATE_CONFLICT', 409);
    const attempt: Attempt = {
      threadId: thread,
      reference: crypto.randomUUID(),
      input: immutableInput(body),
      phase: 'working',
      listening: true,
      polls: 0,
    };
    this.put(thread, attempt);
    return this.listen(thread, attempt);
  }
  replay(thread: string) {
    const attempt = this.snapshot.attempts.get(thread);
    if (!attempt || attempt.operationId || attempt.phase !== 'unknown' || attempt.listening)
      throw new ApiError('STATE_CONFLICT', 409);
    this.authorize(attempt.input);
    this.update(thread, {
      phase: 'working',
      listening: true,
      error: undefined,
      recoveryError: undefined,
    });
    return this.listen(thread, attempt);
  }
  private authorize(body: MessageBody) {
    messageBody.parse(body);
    if (
      !this.identity.has('ads.read') ||
      (body.intent === 'start_proposal' && !this.identity.has('ads.manage'))
    )
      throw new ApiError('FORBIDDEN', 403);
    if (body.intent === 'start_proposal' && !this.readiness.generation)
      throw new ApiError('GENERATION_UNAVAILABLE');
  }
  stopListening(thread: string) {
    this.streams.get(thread)?.abort();
  }
  private async listen(thread: string, attempt: Attempt) {
    const epoch = this.identity.getSnapshot().epoch;
    const controller = new AbortController();
    this.streams.set(thread, controller);
    const current = () =>
      this.identity.isCurrent(epoch) &&
      this.snapshot.attempts.get(thread)?.reference === attempt.reference;
    let done = false;
    const parser = new SseParser((frame) => {
      if (!current()) throw new ApiError('CANCELLED');
      const existing = this.snapshot.attempts.get(thread)!;
      const value = decodeFrame(frame, existing.operationId);
      if (done) throw new ApiError('INVALID_RESPONSE');
      this.update(thread, { operationId: value.operation_id });
      if (value.type === 'error')
        this.update(thread, {
          error: new ApiError(
            value.data.error.code,
            0,
            value.data.request_id,
            value.data.error.details,
          ),
        });
      else if (
        value.type === 'text' ||
        value.type === 'proposal_ready' ||
        value.type === 'recommendation_ready'
      ) {
        if (value.type !== value.data.event) throw new ApiError('INVALID_RESPONSE');
        this.update(thread, {
          result: decodeResult(attempt.input.intent, value.data, attempt.input),
          display: value.data.display,
        });
      } else if (value.type === 'done') {
        done = true;
        const now = this.snapshot.attempts.get(thread)!;
        const phase =
          value.data.poll_required || value.data.status === 'RUNNING'
            ? 'pending'
            : value.data.status === 'COMPLETED' && now.result && !now.error
              ? 'completed'
              : value.data.status === 'FAILED' && now.error
                ? 'failed'
                : 'pending';
        this.update(thread, { phase });
      }
    });
    try {
      await this.api.client.stream(`/api/v1/assistant/threads/${thread}/messages`, {
        body: attempt.input,
        idempotencyKey: attempt.reference,
        signal: controller.signal,
        deadlineMs: assistantTransport.deadlineMs,
        onHeaders: (headers) => {
          if (!current()) throw new ApiError('CANCELLED');
          const id = headers.get('X-Assistant-Operation-ID');
          if (id !== null) {
            const parsed = uuid.safeParse(id);
            if (!parsed.success) throw new ApiError('INVALID_RESPONSE');
            this.update(thread, { operationId: parsed.data });
          }
        },
        onChunk: (chunk) => parser.push(chunk),
        onEnd: () => parser.finish(),
      });
      if (current() && !done)
        this.update(thread, {
          phase: this.snapshot.attempts.get(thread)?.operationId ? 'pending' : 'unknown',
        });
    } catch (error) {
      if (current()) {
        const safe = error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE');
        const accepted = this.snapshot.attempts.get(thread)?.operationId;
        const rejection = !accepted && safe.status >= 400 && safe.status < 500;
        this.update(thread, {
          phase: rejection ? 'failed' : accepted ? 'pending' : 'unknown',
          error: safe,
        });
      }
    } finally {
      if (this.streams.get(thread) === controller) this.streams.delete(thread);
      if (current()) {
        this.update(thread, { listening: false });
        const now = this.snapshot.attempts.get(thread);
        if (
          now?.operationId &&
          now.phase === 'pending' &&
          this.active === thread &&
          document.visibilityState === 'visible'
        ) {
          await this.recover(thread).catch(() => {});
        }
      }
    }
  }
  recover(thread: string, automatic = false): Promise<AssistantOperation> {
    const prior = this.recoveries.get(thread);
    if (prior) return prior;
    const attempt = this.snapshot.attempts.get(thread);
    if (!attempt?.operationId || attempt.listening) throw new ApiError('STATE_CONFLICT', 409);
    if (
      automatic &&
      (attempt.recoveryError || attempt.polls >= assistantTransport.maxAutomaticPolls)
    )
      throw new ApiError('STATE_CONFLICT', 409);
    const epoch = this.identity.getSnapshot().epoch;
    const current = () =>
      this.identity.isCurrent(epoch) &&
      this.snapshot.attempts.get(thread)?.reference === attempt.reference;
    if (automatic) this.update(thread, { polls: attempt.polls + 1 });
    const task = this.api
      .operation(thread, attempt.operationId)
      .then((receipt) => {
        if (!current()) throw new ApiError('CANCELLED');
        if (
          receipt.thread_id !== thread ||
          receipt.operation_id !== attempt.operationId ||
          receipt.intent !== attempt.input.intent
        )
          throw new ApiError('INVALID_RESPONSE');
        const result = receipt.result
          ? decodeResult(receipt.intent, receipt.result, attempt.input)
          : undefined;
        this.update(thread, {
          phase:
            receipt.status === 'RUNNING'
              ? 'pending'
              : receipt.status === 'COMPLETED'
                ? 'completed'
                : 'failed',
          result,
          display: receipt.result?.display,
          recoveryError: undefined,
          error: receipt.failure_code ? new ApiError(receipt.failure_code) : undefined,
        });
        return receipt;
      })
      .catch((error: unknown) => {
        if (current())
          this.update(thread, {
            phase: 'pending',
            recoveryError: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
          });
        throw error;
      })
      .finally(() => {
        if (this.recoveries.get(thread) === task) this.recoveries.delete(thread);
      });
    this.recoveries.set(thread, task);
    return task;
  }
  async loadThread(id: string, signal?: AbortSignal): Promise<ThreadView> {
    const epoch = this.identity.getSnapshot().epoch;
    const view = await this.api.thread(id, signal);
    if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
    if (view.thread.thread_id !== id) throw new ApiError('INVALID_RESPONSE');
    this.remember(id);
    return view;
  }
}

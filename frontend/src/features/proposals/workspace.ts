import type { IdentityStore } from '../auth/store';
import type { CreativeSummary, ProductSummary } from '../catalog/contracts';
import type { Campaign } from '../../shared/api/schemas';
import { ApiError } from '../../shared/api/errors';
import { ProposalApi } from './api';
import {
  materialMatches,
  type Approval,
  type Execution,
  type GeneratedProposal,
  type GenerateInput,
  type Proposal,
} from './contracts';
export interface ProposalReadiness {
  generation: boolean;
  publication: boolean;
}
// No VITE flag or host boolean closes backend acceptance defects. Production stays gated.
export const releaseReadiness: Readonly<ProposalReadiness> = Object.freeze({
  generation: false,
  publication: false,
});
export interface WizardInput {
  account: string;
  product?: ProductSummary;
  creative?: CreativeSummary;
  objective: GenerateInput['objective'];
  budget: string;
  locations: string;
  instructions: string;
}
export const emptyInput = (): WizardInput => ({
  account: '',
  objective: 'SALES',
  budget: '',
  locations: 'MA',
  instructions: '',
});
export interface Operation<T> {
  phase: 'sending' | 'confirmed' | 'pending' | 'unknown' | 'failed';
  reference: string;
  result?: T;
  error?: ApiError;
}
export interface Review {
  full: GeneratedProposal;
  product?: ProductSummary;
  creative?: CreativeSummary;
  approval?: Approval;
  approvalOperation?: Operation<Approval>;
  decisionOperation?: Operation<Approval>;
  publication?: Operation<Execution>;
  observedDraft?: Proposal;
  observedCampaign?: Campaign;
}
interface Snapshot {
  input: WizardInput;
  dirty: boolean;
  step: number;
  generation?: Operation<GeneratedProposal>;
  reviews: ReadonlyMap<string, Review>;
}
export function unknownOutcome(error: unknown) {
  return (
    !(error instanceof ApiError) ||
    error.status >= 500 ||
    [
      'TIMEOUT',
      'NETWORK_ERROR',
      'CANCELLED',
      'INVALID_RESPONSE',
      'UPSTREAM_INVALID_RESPONSE',
    ].includes(error.code)
  );
}
export class ProposalWorkspace {
  private snapshot: Snapshot = { input: emptyInput(), dirty: false, step: 0, reviews: new Map() };
  private listeners = new Set<() => void>();
  private tasks = new Map<string, Promise<unknown>>();
  private generationInput?: string;
  private generationController?: AbortController;
  constructor(
    readonly identity: IdentityStore,
    readonly api: ProposalApi,
    readonly readiness: Readonly<ProposalReadiness>,
  ) {}
  getSnapshot = () => this.snapshot;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  private update(patch: Partial<Snapshot>) {
    this.snapshot = { ...this.snapshot, ...patch };
    for (const notify of this.listeners) notify();
  }
  clear() {
    this.generationController?.abort();
    this.tasks.clear();
    this.generationInput = undefined;
    this.update({
      input: emptyInput(),
      dirty: false,
      step: 0,
      generation: undefined,
      reviews: new Map(),
    });
  }
  setInput(patch: Partial<WizardInput>) {
    if (this.snapshot.generation) throw new ApiError('STATE_CONFLICT');
    this.update({ input: { ...this.snapshot.input, ...patch }, dirty: true });
  }
  step(step: number) {
    this.update({ step });
  }
  discardInput() {
    this.update({ dirty: false, input: emptyInput() });
  }
  newProposal() {
    this.generationController?.abort();
    this.generationInput = undefined;
    this.tasks.delete('generate');
    this.update({ generation: undefined, input: emptyInput(), dirty: false, step: 0 });
  }
  private guard(permission: 'ads.manage' | 'ads.approve') {
    if (!this.identity.has(permission)) throw new ApiError('FORBIDDEN', 403);
  }
  private put(id: string, patch: Partial<Review>) {
    const prior = this.snapshot.reviews.get(id);
    if (!prior) throw new ApiError('REVIEW_UNAVAILABLE');
    const reviews = new Map(this.snapshot.reviews);
    reviews.set(id, { ...prior, ...patch });
    this.update({ reviews });
  }
  private once<T>(key: string, action: () => Promise<T>): Promise<T> {
    const prior = this.tasks.get(key);
    if (prior) return prior as Promise<T>;
    // Install before work begins: rapid clicks share the same logical action.
    const task = Promise.resolve().then(action);
    this.tasks.set(key, task);
    return task;
  }
  generate(input: GenerateInput): Promise<GeneratedProposal> {
    this.guard('ads.manage');
    if (!this.readiness.generation) throw new ApiError('GENERATION_UNAVAILABLE');
    const fingerprint = JSON.stringify(input);
    if (this.generationInput && this.generationInput !== fingerprint)
      throw new ApiError('STATE_CONFLICT', 409);
    this.generationInput = fingerprint;
    return this.once('generate', async () => {
      const epoch = this.identity.getSnapshot().epoch;
      const reference = crypto.randomUUID();
      const controller = new AbortController();
      this.generationController = controller;
      this.update({ generation: { phase: 'sending', reference } });
      try {
        const full = await this.api.generate(input, reference, controller.signal);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        const { product, creative } = this.snapshot.input;
        const reviews = new Map(this.snapshot.reviews);
        reviews.set(full.draft_id, {
          full,
          product: product?.productId === full.product_id ? product : undefined,
          creative: creative?.creativeId === full.creative_id ? creative : undefined,
        });
        this.update({
          reviews,
          dirty: false,
          generation: { phase: 'confirmed', reference, result: full },
          step: 3,
        });
        return full;
      } catch (error) {
        if (this.identity.isCurrent(epoch))
          this.update({
            generation: {
              reference,
              phase: unknownOutcome(error) ? 'unknown' : 'failed',
              error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
            },
          });
        throw error;
      }
    });
  }
  stopWaiting() {
    this.generationController?.abort();
  }
  requestApproval(id: string): Promise<Approval> {
    this.guard('ads.manage');
    return this.once(`request:${id}`, () =>
      this.approvalAction(id, 'approvalOperation', async (review) => {
        const base = await this.api.get(id);
        if (
          !materialMatches(base, review.full) ||
          !['DRAFT', 'PENDING_APPROVAL'].includes(base.status)
        )
          throw new ApiError('REVIEW_CHANGED', 409);
        const approval = await this.api.requestApproval(id);
        const fresh = await this.api.get(id);
        if (
          approval.status !== 'PENDING' ||
          approval.proposal_version !== review.full.version ||
          fresh.version !== approval.proposal_version + 1 ||
          fresh.status !== 'PENDING_APPROVAL' ||
          !materialMatches(fresh, review.full)
        )
          throw new ApiError('REVIEW_CHANGED', 409);
        return approval;
      }),
    );
  }
  decide(id: string, decision: 'APPROVE' | 'REJECT'): Promise<Approval> {
    this.guard('ads.approve');
    return this.once(`decision:${id}`, () =>
      this.approvalAction(id, 'decisionOperation', async (review) => {
        const approval = review.approval;
        if (!approval || approval.status !== 'PENDING') throw new ApiError('REVIEW_UNAVAILABLE');
        const fresh = await this.api.get(id);
        if (
          !materialMatches(fresh, review.full) ||
          fresh.status !== 'PENDING_APPROVAL' ||
          fresh.version !== approval.proposal_version + 1 ||
          approval.proposal_version !== review.full.version
        )
          throw new ApiError('REVIEW_CHANGED', 409);
        const result = await this.api.decide(id, approval.approval_id, decision);
        if (
          result.payload_hash !== approval.payload_hash ||
          result.proposal_version !== approval.proposal_version ||
          result.expires_at !== approval.expires_at
        )
          throw new ApiError('INVALID_RESPONSE', 200);
        return result;
      }),
    );
  }
  private async approvalAction(
    id: string,
    field: 'approvalOperation' | 'decisionOperation',
    action: (review: Review) => Promise<Approval>,
  ) {
    const review = this.snapshot.reviews.get(id);
    if (!review) throw new ApiError('REVIEW_UNAVAILABLE');
    const epoch = this.identity.getSnapshot().epoch;
    const reference = crypto.randomUUID();
    this.put(id, { [field]: { phase: 'sending', reference } });
    try {
      const approval = await action(review);
      if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
      this.put(id, { approval, [field]: { phase: 'confirmed', reference, result: approval } });
      return approval;
    } catch (error) {
      if (this.identity.isCurrent(epoch))
        this.put(id, {
          [field]: {
            phase: unknownOutcome(error) ? 'unknown' : 'failed',
            reference,
            error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
          },
        });
      throw error;
    }
  }
  publish(id: string): Promise<Execution> {
    this.guard('ads.manage');
    if (!this.readiness.publication) throw new ApiError('PUBLICATION_UNAVAILABLE');
    return this.once(`publish:${id}`, async () => {
      const review = this.snapshot.reviews.get(id);
      if (!review?.approval || review.approval.status !== 'APPROVED')
        throw new ApiError('REVIEW_UNAVAILABLE');
      const epoch = this.identity.getSnapshot().epoch;
      const reference = crypto.randomUUID();
      const base = await this.api.get(id);
      if (
        !materialMatches(base, review.full) ||
        base.status !== 'APPROVED' ||
        base.version !== review.approval.proposal_version + 2
      )
        throw new ApiError('REVIEW_CHANGED', 409);
      if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
      this.put(id, { publication: { phase: 'sending', reference } });
      try {
        const result = await this.api.publish(id, reference);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        if (result.approval_id !== review.approval.approval_id)
          throw new ApiError('INVALID_RESPONSE', 200);
        this.put(id, {
          publication: {
            phase:
              result.status === 'PUBLISHED'
                ? 'confirmed'
                : result.status === 'FAILED'
                  ? 'failed'
                  : 'pending',
            reference,
            result,
          },
        });
        return result;
      } catch (error) {
        if (this.identity.isCurrent(epoch))
          this.put(id, {
            publication: {
              phase: unknownOutcome(error) ? 'unknown' : 'failed',
              reference,
              error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
            },
          });
        throw error;
      }
    });
  }
  async observe(id: string) {
    const epoch = this.identity.getSnapshot().epoch;
    const [draft, campaign] = await Promise.allSettled([this.api.get(id), this.api.campaign(id)]);
    if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
    if (this.snapshot.reviews.has(id))
      this.put(id, {
        observedDraft: draft.status === 'fulfilled' ? draft.value : undefined,
        observedCampaign: campaign.status === 'fulfilled' ? campaign.value : undefined,
      });
    if (draft.status === 'rejected' && campaign.status === 'rejected') throw draft.reason;
  }
}

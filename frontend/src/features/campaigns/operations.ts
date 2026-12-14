import type { IdentityStore } from '../auth/store';
import type { Campaign } from '../../shared/api/schemas';
import type { ReportingRange } from '../../shared/ui/dates';
import { ApiError } from '../../shared/api/errors';
import { unknownOutcome, type Operation } from '../proposals/workspace';
import type { AnalysisRun } from '../recommendations/contracts';
import type { StatusAction } from './contracts';
import { MonitoringApi } from './api';
export interface MonitoringReadiness {
  operations: boolean;
  analysis: boolean;
}
export const monitoringReadiness: Readonly<MonitoringReadiness> = Object.freeze({
  operations: false,
  analysis: false,
});
interface ActionOperation extends Operation<StatusAction> {
  action: 'PAUSE' | 'RESUME';
  observed?: Campaign;
}
interface Snapshot {
  actions: ReadonlyMap<string, ActionOperation>;
  analyses: ReadonlyMap<string, Operation<AnalysisRun>>;
}
export function analysisKey(id: string, range: ReportingRange) {
  return `${id}:${range.date_start}:${range.date_end}`;
}
export class MonitoringOperations {
  private snapshot: Snapshot = { actions: new Map(), analyses: new Map() };
  private tasks = new Map<string, Promise<unknown>>();
  private listeners = new Set<() => void>();
  constructor(
    readonly identity: IdentityStore,
    readonly api: MonitoringApi,
    readonly readiness: Readonly<MonitoringReadiness>,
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
    for (const listener of this.listeners) listener();
  }
  private putAction(id: string, value: ActionOperation) {
    const actions = new Map(this.snapshot.actions);
    actions.set(id, value);
    this.update({ actions });
  }
  private putAnalysis(key: string, value: Operation<AnalysisRun>) {
    const analyses = new Map(this.snapshot.analyses);
    analyses.set(key, value);
    this.update({ analyses });
  }
  clear() {
    this.tasks.clear();
    this.update({ actions: new Map(), analyses: new Map() });
  }
  private guard() {
    if (!this.identity.has('ads.read') || !this.identity.has('ads.manage'))
      throw new ApiError('FORBIDDEN', 403);
  }
  action(id: string, action: 'PAUSE' | 'RESUME'): Promise<StatusAction> {
    this.guard();
    if (!this.readiness.operations) throw new ApiError('OPERATIONS_UNAVAILABLE');
    const taskKey = `action:${id}`;
    const prior = this.snapshot.actions.get(id);
    const task = this.tasks.get(taskKey);
    if (task && (!prior || prior.action === action)) return task as Promise<StatusAction>;
    if (prior && ['sending', 'pending', 'unknown', 'failed'].includes(prior.phase))
      throw new ApiError('STATE_CONFLICT', 409);
    const epoch = this.identity.getSnapshot().epoch;
    const reference = crypto.randomUUID();
    this.putAction(id, { action, reference, phase: 'sending' });
    const pending = Promise.resolve().then(async () => {
      let sent = false;
      try {
        const fresh = await this.api.campaign(id);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        if (
          fresh.status === 'RECONCILIATION_REQUIRED' ||
          fresh.upstream_state_warning ||
          !['ACTIVE', 'PAUSED', 'PUBLISHED'].includes(fresh.status)
        )
          throw new ApiError('STATE_CONFLICT', 409);
        sent = true;
        const response = await this.api.action(id, action, reference);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        const result = response.data;
        const desired = action === 'PAUSE' ? 'PAUSED' : 'ACTIVE';
        const confirmed =
          response.status === 200 &&
          result.campaign.status === desired &&
          result.campaign.external_status === desired &&
          !result.campaign.upstream_state_warning;
        this.putAction(id, {
          action,
          reference,
          phase: confirmed ? 'confirmed' : 'pending',
          result,
        });
        return result;
      } catch (error) {
        if (this.identity.isCurrent(epoch))
          this.putAction(id, {
            action,
            reference,
            phase: sent && unknownOutcome(error) ? 'unknown' : 'failed',
            error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
          });
        throw error;
      }
    });
    this.tasks.set(taskKey, pending);
    return pending;
  }
  async observe(id: string) {
    const epoch = this.identity.getSnapshot().epoch;
    const campaign = await this.api.campaign(id);
    if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
    const operation = this.snapshot.actions.get(id);
    if (operation) this.putAction(id, { ...operation, observed: campaign });
    return campaign; // Observation does not resolve an uncertain mutation.
  }
  analyze(id: string, range: ReportingRange): Promise<AnalysisRun> {
    this.guard();
    if (!this.readiness.analysis) throw new ApiError('ANALYSIS_UNAVAILABLE');
    const key = analysisKey(id, range),
      taskKey = `analysis:${key}`;
    const prior = this.tasks.get(taskKey);
    if (prior) return prior as Promise<AnalysisRun>;
    const epoch = this.identity.getSnapshot().epoch,
      reference = crypto.randomUUID();
    this.putAnalysis(key, { reference, phase: 'sending' });
    const pending = Promise.resolve().then(async () => {
      try {
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        const result = await this.api.analyze(id, range, reference);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        this.putAnalysis(key, {
          reference,
          phase:
            result.status === 'RUNNING'
              ? 'pending'
              : result.status === 'FAILED'
                ? 'failed'
                : 'confirmed',
          result,
        });
        return result;
      } catch (error) {
        if (this.identity.isCurrent(epoch))
          this.putAnalysis(key, {
            reference,
            phase: unknownOutcome(error) ? 'unknown' : 'failed',
            error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
          });
        throw error;
      }
    });
    this.tasks.set(taskKey, pending);
    return pending;
  }
}

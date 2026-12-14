import {
  capabilities,
  sessionSchema,
  type HostIdentityAdapter,
  type HostSession,
  type Permission,
} from './host';

export interface IdentitySnapshot {
  phase: 'checking' | 'setup' | 'signed-out' | 'authenticated' | 'unavailable';
  epoch: number;
  session: HostSession | null;
  expired: boolean;
}
export class IdentityStore {
  private snapshot: IdentitySnapshot;
  private listeners = new Set<() => void>();
  private unsubscribe?: () => void;
  constructor(readonly host?: HostIdentityAdapter) {
    this.snapshot = { phase: host ? 'checking' : 'setup', epoch: 0, session: null, expired: false };
  }
  getSnapshot = () => this.snapshot;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  private publish(snapshot: IdentitySnapshot) {
    this.snapshot = snapshot;
    for (const listener of this.listeners) listener();
  }
  start() {
    if (this.host && !this.unsubscribe) {
      this.unsubscribe = this.host.subscribe(() => {
        void this.reload();
      });
      void this.reload();
    }
    return () => {
      this.unsubscribe?.();
      this.unsubscribe = undefined;
    };
  }
  reload = async () => {
    if (!this.host) return;
    const epoch = this.snapshot.epoch + 1;
    this.publish({ phase: 'checking', epoch, session: null, expired: false });
    try {
      const raw = await this.host.getSession();
      const session = raw === null ? null : sessionSchema.parse(raw);
      if (this.snapshot.epoch !== epoch) return;
      this.publish({
        phase: session ? 'authenticated' : 'signed-out',
        epoch,
        session,
        expired: false,
      });
    } catch {
      if (this.snapshot.epoch === epoch)
        this.publish({ phase: 'unavailable', epoch, session: null, expired: false });
    }
  };
  runHostAction = async (action: () => Promise<void>) => {
    const epoch = this.snapshot.epoch;
    try {
      await action();
      if (this.snapshot.epoch === epoch) await this.reload();
    } catch {
      if (this.snapshot.epoch === epoch) this.clear();
    }
  };
  expire(epoch: number) {
    if (this.snapshot.epoch === epoch)
      this.publish({ phase: 'signed-out', epoch: epoch + 1, session: null, expired: true });
  }
  clear() {
    this.publish({
      phase: 'signed-out',
      epoch: this.snapshot.epoch + 1,
      session: null,
      expired: false,
    });
  }
  has(permission: Permission) {
    return this.snapshot.session ? capabilities(this.snapshot.session).has(permission) : false;
  }
  isCurrent(epoch: number) {
    return this.snapshot.epoch === epoch && this.snapshot.phase === 'authenticated';
  }
}

import { vi } from 'vitest';
import type { HostIdentityAdapter, HostSession } from '../features/auth/host';
export const sellerA = '22222222-2222-4222-8222-222222222222';
export const sellerB = '33333333-3333-4333-8333-333333333333';
export const connectionId = '44444444-4444-4444-8444-444444444444';
export const requestId = '55555555-5555-4555-8555-555555555555';
export function session(overrides: Partial<HostSession> = {}): HostSession {
  return {
    sellerId: sellerA,
    principalId: '11111111-1111-4111-8111-111111111111',
    roles: ['ads_manager'],
    permissions: [],
    isPlatformAdmin: false,
    displayName: 'Fixture seller',
    ...overrides,
  };
}
export function testHost(initial: HostSession | null = session()) {
  let current = initial;
  const listeners = new Set<() => void>();
  const host: HostIdentityAdapter & { setSession(value: HostSession | null): void } = {
    version: 1,
    getSession: vi.fn(async () => current),
    getAccessToken: vi.fn(async () => `fixture-bearer-${current?.sellerId ?? 'none'}`),
    subscribe(listener) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    setSession(value) {
      current = value;
      for (const listener of listeners) listener();
    },
  };
  return host;
}
export const connection = {
  connection_id: connectionId,
  status: 'CONNECTED',
  scopes: ['ads_read'],
  expires_at: null,
  created_at: '2026-10-01T12:00:00Z',
};
export const account = {
  external_account_id: 'act_fixture',
  name: 'Fixture MAD account',
  currency: 'MAD',
  is_active: true,
};

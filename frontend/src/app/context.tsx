import { createContext, useContext, useMemo, useSyncExternalStore } from 'react';
import type { Runtime } from './runtime';
import { displayLocale, usePreferences } from './preferences';
export const RuntimeContext = createContext<Runtime | null>(null);
export function useRuntime() {
  const context = useContext(RuntimeContext);
  if (!context) throw new Error('Runtime provider is required');
  return context;
}
export function useIdentity() {
  const { identity } = useRuntime();
  return useSyncExternalStore(identity.subscribe, identity.getSnapshot);
}
export function useScope() {
  const { session, epoch } = useIdentity();
  const seller = session?.sellerId ?? null,
    principal = session?.principalId ?? null;
  return useMemo(() => ['identity', seller, principal, epoch] as const, [seller, principal, epoch]);
}

export function useDisplayLocale() {
  const snapshot = useIdentity();
  const preferences = usePreferences();
  return displayLocale(snapshot.session?.locale, preferences.numberLocale);
}

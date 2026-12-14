import { useSyncExternalStore } from 'react';
import { z } from '../shared/api/validation-policy';
const schema = z.object({
  numberLocale: z.enum(['platform', 'en-MA', 'fr-MA']),
  density: z.enum(['comfortable', 'compact']),
});
export type Preferences = z.infer<typeof schema>;
const key = 'maroc-affiliate-display-preferences';
const defaults: Preferences = { numberLocale: 'platform', density: 'comfortable' };
function load(): Preferences {
  try {
    const raw = localStorage.getItem(key);
    return raw ? schema.parse(JSON.parse(raw)) : defaults;
  } catch {
    return defaults;
  }
}
let current = load();
const listeners = new Set<() => void>();
export function savePreferences(preferences: Preferences) {
  current = schema.parse(preferences);
  try {
    localStorage.setItem(key, JSON.stringify(current));
  } catch {
    /* Display preferences still work in memory. */
  }
  for (const listener of listeners) listener();
}
export function usePreferences() {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    () => current,
  );
}

export function displayLocale(
  hostLocale: string | undefined,
  preference: Preferences['numberLocale'],
) {
  const candidate = preference === 'platform' ? hostLocale || 'en-MA' : preference;
  try {
    return new Intl.NumberFormat(candidate).resolvedOptions().locale;
  } catch {
    return 'en-MA';
  }
}

import { z } from '../../shared/api/validation-policy';
import type { CatalogSelectors } from '../catalog/contracts';

export const permissionSchema = z.enum(['ads.read', 'ads.manage', 'ads.approve', 'ads.admin']);
export type Permission = z.infer<typeof permissionSchema>;
const roles = ['ads_viewer', 'ads_manager', 'ads_approver', 'ads_admin'] as const;
export const sessionSchema = z.object({
  sellerId: z.string().uuid(),
  principalId: z.string().uuid(),
  sessionId: z.string().uuid().optional(),
  displayName: z.string().max(120).optional(),
  sellerName: z.string().max(120).optional(),
  roles: z.array(z.enum(roles)).default([]),
  permissions: z.array(permissionSchema).default([]),
  isPlatformAdmin: z.boolean().default(false),
  locale: z.string().max(40).optional(),
});
export type HostSession = z.infer<typeof sessionSchema>;
export interface HostIdentityAdapter {
  version: 1;
  getSession(): Promise<HostSession | null>;
  getAccessToken(options: { signal: AbortSignal }): Promise<string | null>;
  subscribe(listener: () => void): () => void;
  signIn?(): Promise<void>;
  signOut?(): Promise<void>;
  refresh?(): Promise<void>;
  catalog?: CatalogSelectors;
  metaOAuth?: {
    scopes: readonly string[];
    launchAuthorization(options: {
      connectionId: string;
      state: string;
      signal: AbortSignal;
    }): Promise<void>;
  };
}
declare global {
  interface Window {
    marocAffiliateHost?: HostIdentityAdapter;
  }
}
export function resolveHost(): HostIdentityAdapter | undefined {
  const host = window.marocAffiliateHost;
  return host?.version === 1 &&
    typeof host.getSession === 'function' &&
    typeof host.getAccessToken === 'function' &&
    typeof host.subscribe === 'function'
    ? host
    : undefined;
}
const grants: Record<(typeof roles)[number], Permission[]> = {
  ads_viewer: ['ads.read'],
  ads_manager: ['ads.read', 'ads.manage'],
  ads_approver: ['ads.read', 'ads.approve'],
  ads_admin: ['ads.read', 'ads.manage', 'ads.approve', 'ads.admin'],
};
export function capabilities(session: HostSession): ReadonlySet<Permission> {
  return new Set([...session.permissions, ...session.roles.flatMap((role) => grants[role])]);
}

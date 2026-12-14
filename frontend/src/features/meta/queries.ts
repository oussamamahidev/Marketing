import { useQuery } from '@tanstack/react-query';
import { z } from '../../shared/api/validation-policy';
import { useIdentity, useRuntime, useScope } from '../../app/context';
import { accountSchema, connectionSchema } from '../../shared/api/schemas';
export function useConnections() {
  const { api, identity } = useRuntime();
  const snapshot = useIdentity();
  const scope = useScope();
  return useQuery({
    queryKey: [...scope, 'meta', 'connections'],
    enabled: snapshot.phase === 'authenticated' && identity.has('ads.read'),
    queryFn: ({ signal }) =>
      api.request('/meta/connections', { schema: z.array(connectionSchema), signal }),
  });
}
export function useAdAccounts() {
  const { api, identity } = useRuntime();
  const snapshot = useIdentity();
  const scope = useScope();
  return useQuery({
    queryKey: [...scope, 'meta', 'accounts'],
    enabled: snapshot.phase === 'authenticated' && identity.has('ads.read'),
    queryFn: ({ signal }) =>
      api.request('/meta/connections/ad-accounts', { schema: z.array(accountSchema), signal }),
  });
}

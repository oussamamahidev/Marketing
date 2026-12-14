import { useQuery } from '@tanstack/react-query';
import { useSyncExternalStore } from 'react';
import { useIdentity, useRuntime, useScope } from '../../app/context';
import { uuid } from '../../shared/api/schemas';
export function useWorkspace() {
  const { proposals } = useRuntime();
  return useSyncExternalStore(proposals.subscribe, proposals.getSnapshot);
}
export function useProposal(id: string | undefined) {
  const { proposals, identity } = useRuntime();
  const scope = useScope();
  const snapshot = useIdentity();
  return useQuery({
    queryKey: [...scope, 'proposal', id],
    enabled:
      snapshot.phase === 'authenticated' && identity.has('ads.read') && uuid.safeParse(id).success,
    queryFn: ({ signal }) => proposals.api.get(id!, signal),
  });
}
export function useProposals(after?: string) {
  const { proposals } = useRuntime();
  const scope = useScope();
  return useQuery({
    queryKey: [...scope, 'proposals', after ?? null],
    queryFn: ({ signal }) => proposals.api.list(after, signal),
  });
}
